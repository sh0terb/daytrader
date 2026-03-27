#!/usr/bin/env node

const { executeTrade } = require('./trade-executor');

async function executeTrades() {
  console.log('Executing crypto trades for signals generated at 2026-03-16T21:15:00.000Z');
  
  // BTC LONG - 10% position
  await executeTrade({
    symbol: 'BTC',
    side: 'buy',
    type: 'market',
    quantity: 0.01,
    rationale: 'Momentum_15m: 0.25% > 0.2% threshold, Momentum_1h: 0.45% > 0.3% threshold. Strong institutional adoption news catalyst. Both timeframes aligned bullish.'
  });
  
  // ETH LONG - 10% position  
  await executeTrade({
    symbol: 'ETH',
    side: 'buy',
    type: 'market',
    quantity: 0.05,
    rationale: 'Momentum_15m: 0.35% > 0.2% threshold, Momentum_1h: 0.55% > 0.3% threshold. Network upgrade news promising lower gas fees. Strong dual-momentum confirmation.'
  });
  
  // BONK LONG - 5% position
  await executeTrade({
    symbol: 'BONK',
    side: 'buy',
    type: 'market',
    quantity: 1010000,
    rationale: 'Memecoin season active. Momentum_15m: 0.45%, Momentum_1h: 0.65%. News: "BONK spikes 15%". High volatility opportunity for scalp.'
  });
  
  // PEPE LONG - 5% position
  await executeTrade({
    symbol: 'PEPE',
    side: 'buy',
    type: 'market',
    quantity: 5050000,
    rationale: 'Memecoin with renewed retail interest. Momentum_15m: 0.55%, Momentum_1h: 0.75%. Strongest momentum in watchlist. Higher risk/reward.'
  });
  
  console.log('All crypto trades executed successfully');
}

executeTrades().catch(console.error);