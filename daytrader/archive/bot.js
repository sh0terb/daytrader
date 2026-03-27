/**
 * Main Entry Point for Trading Bot
 */

const TradingBot = require('./enhancedBot');
const config = require('./config');

// Validate configuration
function validateConfig() {
    const errors = [];
    
    if (!config.SYMBOL) {
        errors.push('SYMBOL is required');
    }
    
    if (config.POSITION_SIZE <= 0) {
        errors.push('POSITION_SIZE must be positive');
    }
    
    if (config.LEVERAGE <= 0) {
        errors.push('LEVERAGE must be positive');
    }
    
    return errors;
}

async function main() {
    console.log('='.repeat(50));
    console.log('Trading Bot Starting...');
    console.log('='.repeat(50));
    
    // Validate config
    const errors = validateConfig();
    if (errors.length > 0) {
        console.error('Configuration errors:');
        errors.forEach(err => console.error(`  - ${err}`));
        process.exit(1);
    }
    
    // Create bot instance
    const bot = new TradingBot();
    
    // Handle shutdown
    process.on('SIGINT', async () => {
        console.log('\nShutting down...');
        await bot.stop();
        process.exit(0);
    });
    
    process.on('SIGTERM', async () => {
        console.log('\nShutting down...');
        await bot.stop();
        process.exit(0);
    });
    
    // Start the bot
    await bot.start();
    
    // Keep running
    console.log('Bot is running. Press Ctrl+C to stop.');
}

// Run if called directly
if (require.main === module) {
    main().catch(err => {
        console.error('Fatal error:', err);
        process.exit(1);
    });
}

module.exports = { main };