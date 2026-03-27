const { SafeTradeClient } = require('./SafeTradeClient');
const RiskManager = require('./riskManager');
const fs = require('fs').promises;
const path = require('path');

// State file path
const STATE_FILE = path.join(__dirname, 'state', 'trading-state.json');
const RISK_STATE_FILE = path.join(__dirname, 'state', 'risk-state.json');

/**
 * Safe number formatting helper
 */
function safeToFixed(value, decimals = 2) {
    if (value === undefined || value === null || isNaN(value)) {
        return '0.00';
    }
    const num = Number(value);
    if (isNaN(num)) {
        return '0.00';
    }
    return num.toFixed(decimals);
}

/**
 * Safe number getter
 */
function safeNumber(value, defaultValue = 0) {
    if (value === undefined || value === null) {
        return defaultValue;
    }
    const num = Number(value);
    return isNaN(num) ? defaultValue : num;
}

/**
 * Safe state loader with defaults
 */
async function loadState() {
    try {
        const data = await fs.readFile(STATE_FILE, 'utf8');
        const parsed = JSON.parse(data);
        
        // Ensure all required properties exist with defaults
        return {
            balance: {
                usd: safeNumber(parsed?.balance?.usd, 0),
                btc: safeNumber(parsed?.balance?.btc, 0)
            },
            lastTrade: parsed?.lastTrade || null,
            lastTradeTime: parsed?.lastTradeTime || null,
            openPosition: parsed?.openPosition || null,
            ...parsed
        };
    } catch (error) {
        // Return default state if file doesn't exist or is invalid
        console.log('Creating new state file with defaults...');
        return {
            balance: { usd: 0, btc: 0 },
            lastTrade: null,
            lastTradeTime: null,
            openPosition: null,
            trades: []
        };
    }
}

/**
 * Safe state saver
 */
async function saveState(state) {
    try {
        const stateDir = path.dirname(STATE_FILE);
        await fs.mkdir(stateDir, { recursive: true });
        await fs.writeFile(STATE_FILE, JSON.stringify(state, null, 2));
    } catch (error) {
        console.error('Failed to save state:', error.message);
    }
}

/**
 * Main trading bot class with safe number handling
 */
class TradingBot {
    constructor(config = {}) {
        this.client = new SafeTradeClient(config);
        this.riskManager = new RiskManager(config.risk || {});
        this.state = null;
        this.running = false;
        this.interval = config.interval || 60000; // 1 minute default
    }

    async initialize() {
        console.log('Initializing trading bot...');
        
        // Load state safely
        this.state = await loadState();
        console.log(`State loaded. Balance: $${safeToFixed(this.state.balance.usd)}`);
        
        // Initialize risk manager
        try {
            await this.riskManager.initialize();
        } catch (error) {
            console.error('Risk manager init failed, using defaults:', error.message);
        }
        
        console.log('Bot initialized successfully');
        return true;
    }

    async start() {
        if (this.running) {
            console.log('Bot already running');
            return;
        }
        
        console.log('Starting trading bot...');
        this.running = true;
        
        // Run initial tick
        await this.tick();
        
        // Schedule regular ticks
        this.timer = setInterval(() => this.tick(), this.interval);
        
        console.log('Bot started');
    }

    async stop() {
        console.log('Stopping trading bot...');
        this.running = false;
        if (this.timer) {
            clearInterval(this.timer);
            this.timer = null;
        }
        
        // Save final state
        if (this.state) {
            await saveState(this.state);
        }
        
        console.log('Bot stopped');
    }

    async tick() {
        try {
            console.log('\n=== Trading Tick ===');
            console.log(`Time: ${new Date().toISOString()}`);
            
            // Get current prices
            const prices = await this.client.getPrices();
            console.log(`BTC Price: $${safeToFixed(prices?.btc?.usd)}`);
            
            // Calculate portfolio value
            const portfolioValue = this.calculatePortfolioValue(prices);
            console.log(`Portfolio Value: $${safeToFixed(portfolioValue)}`);
            
            // Update risk manager with current state
            if (this.riskManager && typeof this.riskManager.update === 'function') {
                await this.riskManager.update({
                    portfolioValue,
                    balance: this.state.balance,
                    prices
                });
            }
            
            // Execute trading logic
            await this.executeStrategy(prices);
            
            // Save state
            await saveState(this.state);
            
        } catch (error) {
            console.error('Tick error:', error.message);
            // Don't crash on errors, continue running
        }
    }

    calculatePortfolioValue(prices) {
        const btcPrice = safeNumber(prices?.btc?.usd, 0);
        const btcBalance = safeNumber(this.state?.balance?.btc, 0);
        const usdBalance = safeNumber(this.state?.balance?.usd, 0);
        
        return usdBalance + (btcBalance * btcPrice);
    }

    async executeStrategy(prices) {
        // Safe price access
        const btcPrice = safeNumber(prices?.btc?.usd, 0);
        if (btcPrice === 0) {
            console.log('Invalid price, skipping trade');
            return;
        }
        
        // Check if we should trade (simplified logic)
        const shouldBuy = this.shouldBuy(btcPrice);
        const shouldSell = this.shouldSell(btcPrice);
        
        if (shouldBuy) {
            await this.executeBuy(btcPrice);
        } else if (shouldSell) {
            await this.executeSell(btcPrice);
        } else {
            console.log('No trade signal, holding position');
        }
    }

    shouldBuy(price) {
        // Implement your buy logic here
        const usdBalance = safeNumber(this.state?.balance?.usd, 0);
        return usdBalance > 100; // Simple: buy if we have > $100
    }

    shouldSell(price) {
        // Implement your sell logic here
        const btcBalance = safeNumber(this.state?.balance?.btc, 0);
        return btcBalance > 0.01; // Simple: sell if we have > 0.01 BTC
    }

    async executeBuy(price) {
        console.log(`Executing BUY at $${safeToFixed(price)}`);
        // Implement actual buy logic
    }

    async executeSell(price) {
        console.log(`Executing SELL at $${safeToFixed(price)}`);
        // Implement actual sell logic
    }
}

module.exports = TradingBot;