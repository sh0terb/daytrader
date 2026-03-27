// Trading signal generator based on momentum and capital rules
const fs = require('fs');

// Load current state
const state = JSON.parse(fs.readFileSync('state/current_state.json', 'utf8'));

// Capital preservation rules
const equity = state.account.equity;
const maxPerTrade = equity * 0.10; // 10% max per trade
const maxDeployed = equity * 0.50; // 50% max deployed
const currentDeployed = equity - state.account.cash;

console.log('=== CAPITAL PRESERVATION CHECK ===');
console.log(`Equity: $${equity.toFixed(2)}`);
console.log(`Max per trade: $${maxPerTrade.toFixed(2)}`);
console.log(`Max deployed: $${maxDeployed.toFixed(2)}`);
console.log(`Current deployed: $${currentDeployed.toFixed(2)}`);
console.log(`Deployment %: ${((currentDeployed/equity)*100).toFixed(1)}%`);

// Check if we can take new positions
const canTrade = currentDeployed < maxDeployed;
const availableCapital = Math.max(0, maxDeployed - currentDeployed);

console.log(`Can take new positions: ${canTrade}`);
console.log(`Available capital: $${availableCapital.toFixed(2)}`);

// Exit signal check
console.log('\n=== EXIT SIGNAL CHECK ===');
const exitSignals = [];

for (const [symbol, position] of Object.entries(state.positions)) {
  const isCrypto = symbol.endsWith('USD') || ['BTC','ETH','SOL','DOGE','DOT','ARB','XRP','ADA','AVAX','LINK','MATIC','LTC'].includes(symbol);
  
  if (isCrypto) {
    // Crypto exit: momentum_15m < -0.5% AND momentum_1h < -1%
    const mom15m = position.momentum_15m || 0;
    const mom1h = position.momentum_1h || 0;
    
    if (mom15m < -0.5 && mom1h < -1) {
      exitSignals.push({
        symbol,
        type: 'EXIT',
        reason: `Crypto momentum: 15m=${mom15m}%, 1h=${mom1h}%`,
        position_type: 'CRYPTO'
      });
      console.log(`🔴 EXIT SIGNAL: ${symbol} - momentum_15m=${mom15m}%, momentum_1h=${mom1h}%`);
    } else {
      console.log(`🟢 HOLD: ${symbol} - momentum_15m=${mom15m}%, momentum_1h=${mom1h}%`);
    }
  } else {
    // Stock exit: -5% loss
    const pnlPct = position.unrealized_pnl_pct * 100;
    if (pnlPct <= -5) {
      exitSignals.push({
        symbol,
        type: 'EXIT',
        reason: `Stock loss threshold: ${pnlPct.toFixed(2)}%`,
        position_type: 'STOCK'
      });
      console.log(`🔴 EXIT SIGNAL: ${symbol} - Loss: ${pnlPct.toFixed(2)}%`);
    } else {
      console.log(`🟢 HOLD: ${symbol} - P&L: ${pnlPct.toFixed(2)}%`);
    }
  }
}

// Generate signals for watchlist if capital available
const cryptoSignals = [];
const stockSignals = [];

if (canTrade) {
  console.log('\n=== GENERATING NEW SIGNALS ===');
  
  // Crypto watchlist
  const cryptoWatchlist = ['BTCUSD', 'ETHUSD', 'SOLUSD', 'DOTUSD', 'ARBUSD', 'XRPUSD', 'ADAUSD', 'AVAXUSD', 'LINKUSD', 'MATICUSD', 'DOGEUSD', 'LTCUSD'];
  const stockWatchlist = ['SPY', 'QQQ', 'NVDA', 'TSLA', 'AAPL', 'CVX', 'PLTR', 'META', 'AMD', 'MSTR', 'COIN', 'MARA', 'MSFT', 'AMZN', 'XOM'];
  
  // Check crypto opportunities
  for (const symbol of cryptoWatchlist) {
    // Skip if already in position
    if (state.positions[symbol]) continue;
    
    const marketData = state.markets.crypto[symbol];
    if (!marketData) continue;
    
    const mom15m = marketData.momentum_15m || 0;
    const mom1h = marketData.momentum_1h || 0;
    
    // Simple momentum strategy: positive 15m and 1h momentum
    // Confidence based on momentum strength
    let confidence = 50;
    if (mom15m > 0 && mom1h > 0) {
      confidence = Math.min(80, 55 + (mom15m * 10) + (mom1h * 5));
    } else if (mom15m > 0) {
      confidence = Math.min(70, 55 + (mom15m * 10));
    }
    
    if (confidence >= 55) {
      const size = Math.min(maxPerTrade, availableCapital * 0.5); // Use half available per signal
      cryptoSignals.push({
        symbol,
        type: 'LONG',
        confidence: Math.round(confidence),
        size: size.toFixed(2),
        momentum_15m: mom15m,
        momentum_1h: mom1h,
        reason: `Momentum: 15m=${mom15m}%, 1h=${mom1h}%`
      });
      console.log(`🟢 CRYPTO SIGNAL: ${symbol} - Confidence: ${confidence}%, Size: $${size.toFixed(2)}`);
    }
  }
  
  console.log(`Generated ${cryptoSignals.length} crypto signals`);
  
  // For stocks, we'd need market hours check and more data
  // For now, skip stock signals due to limited data
  console.log('Stock signals: SKIPPED (market data limited)');
  
} else {
  console.log('\n=== NO NEW SIGNALS ===');
  console.log('Capital deployment limit reached. Cannot take new positions.');
  console.log('Need to free $' + (currentDeployed - maxDeployed).toFixed(2) + ' to resume trading');
}

// Save signals
if (cryptoSignals.length > 0) {
  fs.writeFileSync('state/crypto_signals.json', JSON.stringify({
    timestamp: new Date().toISOString(),
    signals: cryptoSignals
  }, null, 2));
  console.log(`\n✅ Saved ${cryptoSignals.length} crypto signals to state/crypto_signals.json`);
} else {
  // Write empty file
  fs.writeFileSync('state/crypto_signals.json', JSON.stringify({
    timestamp: new Date().toISOString(),
    signals: [],
    reason: canTrade ? 'No high-confidence setups' : 'Capital limit reached'
  }, null, 2));
}

fs.writeFileSync('state/stock_signals.json', JSON.stringify({
  timestamp: new Date().toISOString(),
  signals: stockSignals,
  reason: 'Stock signals require market hours and additional data'
}, null, 2));

// Prepare Discord message
const discordMsg = {
  market_status: state.market_status,
  circuit_breaker: state.circuit_breaker.tier,
  equity: equity.toFixed(2),
  cash: state.account.cash.toFixed(2),
  deployed_pct: ((currentDeployed/equity)*100).toFixed(1),
  can_trade: canTrade,
  positions: Object.entries(state.positions).map(([symbol, pos]) => ({
    symbol,
    type: symbol.endsWith('USD') ? 'CRYPTO' : 'STOCK',
    pnl_pct: (pos.unrealized_pnl_pct * 100).toFixed(2),
    mom_15m: pos.momentum_15m,
    mom_1h: pos.momentum_1h
  })),
  exit_signals: exitSignals.length,
  new_signals: cryptoSignals.length + stockSignals.length,
  reason: canTrade ? (cryptoSignals.length > 0 ? 'Signals generated' : 'No high-confidence setups') : 'Capital limit reached'
};

fs.writeFileSync('state/discord_update.json', JSON.stringify(discordMsg, null, 2));

console.log('\n=== DISCORD UPDATE READY ===');
console.log(`Exit signals: ${exitSignals.length}`);
console.log(`New signals: ${cryptoSignals.length + stockSignals.length}`);
console.log(`Can trade: ${canTrade}`);
console.log(`Reason: ${discordMsg.reason}`);