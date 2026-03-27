const fs = require('fs');

try {
  const alerts = JSON.parse(fs.readFileSync('state/alerts.json', 'utf8'));
  const watches = JSON.parse(fs.readFileSync('state/watches.json', 'utf8'));
  const positions = JSON.parse(fs.readFileSync('state/positions.json', 'utf8'));
  
  const result = {
    alertCount: alerts.length,
    watchCount: watches.length,
    positionCount: positions.length,
    watches: watches.map(w => w.name).slice(0, 10),
    recentPositions: positions.slice(-5).map(p => ({ name: p.name, price: p.price })),
    lastAlert: alerts.length > 0 ? alerts[alerts.length - 1] : null
  };
  
  fs.writeFileSync('debug-output.json', JSON.stringify(result, null, 2));
  console.log('OK');
} catch (e) {
  console.log('ERROR:', e.message);
}