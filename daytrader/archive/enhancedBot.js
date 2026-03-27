/**
 * Enhanced Trading Bot with Discord Integration
 * Features: Real-time notifications, safe error handling, position tracking
 */

const safeUtils = require('./safeUtils');
const config = require('./config');

class TradingBot {
    constructor() {
        this.positions = new Map();
        this.dailyPnL = 0;
        this.tradeCount = 0;
        this.isRunning = false;
        this.lastPrice = null;
    }
    
    formatPrice(price) {
        return safeUtils.safeToFixed(price, 2);
    }
    
    formatPercent(percent) {
        return safeUtils.safePercent(percent, 2);
    }
    
    formatPnL(pnl) {
        const sign = pnl >= 0 ? '+' : '';
        return sign + this.formatPrice(pnl);
    }
    
    calculatePosition(pnlPercent, positionSize) {
        return safeUtils.safeDivide(pnlPercent, 100) * positionSize;
    }
    
    getStatus() {
        return {
            running: this.isRunning,
            positions: this.positions.size,
            dailyPnL: this.dailyPnL,
            tradeCount: this.tradeCount,
            lastPrice: this.lastPrice
        };
    }
    
    async start() {
        if (this.isRunning) {
            console.log('Bot is already running');
            return;
        }
        
        this.isRunning = true;
        console.log('🚀 Trading bot started');
        console.log(`Symbol: ${config.SYMBOL}`);
        console.log(`Leverage: ${config.LEVERAGE}x`);
        console.log(`Position Size: ${config.POSITION_SIZE}`);
    }
    
    async stop() {
        this.isRunning = false;
        console.log('🛑 Trading bot stopped');
    }
    
    async closeAllPositions() {
        console.log(`Closing ${this.positions.size} positions...`);
        this.positions.clear();
    }
}

module.exports = TradingBot;