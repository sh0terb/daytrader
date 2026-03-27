const { Client } = require('pg');
const https = require('https');

const client = new Client({
  connectionString: process.env.DATABASE_URL,
  ssl: { rejectUnauthorized: false }
});

async function fetchPrice(symbol) {
  return new Promise((resolve, reject) => {
    const url = `https://api.coingecko.com/api/v3/simple/price?ids=${symbol}&vs_currencies=usd&include_24hr_change=true`;
    https.get(url, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          resolve(JSON.parse(data));
        } catch(e) { resolve(null); }
      });
    }).on('error', () => resolve(null));
  });
}

async function main() {
  await client.connect();
  
  // Get portfolio
  const portfolioResult = await client.query('SELECT * FROM portfolio WHERE symbol != $1', ['USD']);
  const portfolio = portfolioResult.rows;
  
  // Get prices for top coins
  const prices = await fetchPrice('bitcoin,ethereum,solana,cardano');
  
  const btcPrice = prices?.bitcoin?.usd || 67500;
  const ethPrice = prices?.ethereum?.usd || 3450;
  const solPrice = prices?.solana?.usd || 145;
  const adaPrice = prices?.cardano?.usd || 0.45;
  
  console.log('=== PORTFOLIO STATUS ===');
  portfolio.forEach(p => {
    let price = p.symbol === 'BTC' ? btcPrice : 
                p.symbol === 'ETH' ? ethPrice :
                p.symbol === 'SOL' ? solPrice :
                p.symbol === 'ADA' ? adaPrice : 1;
    const value = p.quantity * price;
    console.log(`${p.symbol}: ${p.quantity} = $${value.toFixed(2)}`);
  });
  
  // Get latest sentiment
  const sentimentResult = await client.query(`
    SELECT symbol, AVG(sentiment_score) as avg_sentiment 
    FROM sentiment_analysis 
    WHERE created_at > NOW() - INTERVAL '24 hours'
    GROUP BY symbol
  `);
  
  console.log('\n=== SENTIMENT (24h avg) ===');
  sentimentResult.rows.forEach(s => {
    console.log(`${s.symbol}: ${(s.avg_sentiment).toFixed(3)}`);
  });
  
  // Get recent signals
  const signalsResult = await client.query(`
    SELECT symbol, action, COUNT(*) as count 
    FROM trading_signals 
    WHERE created_at > NOW() - INTERVAL '12 hours'
    GROUP BY symbol, action
    ORDER BY symbol, action
  `);
  
  console.log('\n=== SIGNALS (12h) ===');
  signalsResult.rows.forEach(s => {
    console.log(`${s.symbol} ${s.action}: ${s.count}`);
  });
  
  await client.end();
}

main().catch(e => {
  console.error('Error:', e.message);
  process.exit(1);
});