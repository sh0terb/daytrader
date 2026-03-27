const fs = require('fs');
const path = require('path');

// Read state files
const alerts = JSON.parse(fs.readFileSync('state/alerts.json', 'utf8'));
const watches = JSON.parse(fs.readFileSync('state/watches.json', 'utf8'));
const positions = JSON.parse(fs.readFileSync('state/positions.json', 'utf8'));

console.log('=== STATE CHECK ===');
console.log('Alerts:', alerts.length);
console.log('Watches:', watches.length);
console.log('Positions:', positions.length);
console.log('');

if (watches.length > 0) {
  console.log('Watch items:', watches.map(w => w.name).join(', '));
}

if (positions.length > 0) {
  console.log('Recent positions:', positions.slice(-3).map(p => p.name).join(', '));
}

// Check for matches
const watchNames = new Set(watches.map(w => w.name.toLowerCase()));
const matches = positions.filter(p => watchNames.has(p.name.toLowerCase()));
console.log('');
console.log('Matches found:', matches.length);
if (matches.length > 0) {
  console.log('Matched items:', matches.map(m => m.name).join(', '));
}

console.log('=== DONE ===');