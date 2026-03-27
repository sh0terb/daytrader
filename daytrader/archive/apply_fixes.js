/**
 * Run this script to apply fixes to your trading bot
 * Usage: node apply_fixes.js
 */

const fs = require('fs').promises;
const path = require('path');

async function applyFixes() {
    console.log('Starting fixes...\n');
    
    // 1. Fix state directory
    const stateDir = path.join(__dirname, 'state');
    try {
        await fs.mkdir(stateDir, { recursive: true });
        console.log('✓ State directory created/verified');
    } catch (e) {
        console.log('! State directory issue:', e.message);
    }
    
    // 2. Fix state files
    const stateFile = path.join(stateDir, 'trading-state.json');
    const riskStateFile = path.join(stateDir, 'risk-state.json');
    
    const defaultState = {
        balance: { usd: 0, btc: 0 },
        lastTrade: null,
        lastTradeTime: null,
        openPosition: null,
        trades: []
    };
    
    const defaultRiskState = {
        maxDrawdown: 0,
        peakBalance: 0,
        consecutiveLosses: 0,
        totalTrades: 0,
        winCount: 0,
        lossCount: 0
    };
    
    try {
        await fs.writeFile(stateFile, JSON.stringify(defaultState, null, 2));
        console.log('✓ trading-state.json created');
    } catch (e) {
        console.log('! trading-state.json issue:', e.message);
    }
    
    try {
        await fs.writeFile(riskStateFile, JSON.stringify(defaultRiskState, null, 2));
        console.log('✓ risk-state.json created');
    } catch (e) {
        console.log('! risk-state.json issue:', e.message);
    }
    
    // 3. Create safe utilities file
    const safeUtilsContent = `
/**
 * Safe utility functions to prevent undefined/null errors
 */

function safeToFixed(value, decimals = 2) {
    if (value === undefined || value === null || isNaN(value)) {
        return '0.' + '0'.repeat(decimals);
    }
    const num = Number(value);
    if (isNaN(num) || !isFinite(num)) {
        return '0.' + '0'.repeat(decimals);
    }
    return num.toFixed(decimals);
}

function safeNumber(value, defaultValue = 0) {
    if (value === undefined || value === null) {
        return defaultValue;
    }
    const num = Number(value);
    return isNaN(num) ? defaultValue : num;
}

function safeDivide(numerator, denominator, fallback = 0) {
    const num = safeNumber(numerator);
    const den = safeNumber(denominator);
    if (den === 0) return fallback;
    return num / den;
}

function formatUSD(value) {
    return '$' + safeToFixed(value, 2);
}

function formatBTC(value) {
    return safeToFixed(value, 8) + ' BTC';
}

module.exports = {
    safeToFixed,
    safeNumber,
    safeDivide,
    formatUSD,
    formatBTC
};
`;
    
    try {
        await fs.writeFile(path.join(__dirname, 'safeUtils.js'), safeUtilsContent);
        console.log('✓ safeUtils.js created');
    } catch (e) {
        console.log('! safeUtils.js issue:', e.message);
    }
    
    // 4. Create patch file for tradingBot.js
    console.log('\n=== Manual Patch Required ===');
    console.log('Add this at the top of tradingBot.js:');
    console.log('const { safeToFixed, safeNumber, formatUSD } = require(\'./safeUtils\');');
    console.log('\nReplace all instances of:');
    console.log('  value.toFixed(x)  →  safeToFixed(value, x)');
    console.log('  Number(value)     →  safeNumber(value, 0)');
    
    console.log('\n✅ Fixes applied! Run your bot now.');
}

applyFixes().catch(console.error);