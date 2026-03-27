/**
 * Bot Configuration
 * Copy .env.example to .env and fill in your values
 */

module.exports = {
    // Discord Configuration
    DISCORD_TOKEN: process.env.DISCORD_TOKEN || '',
    CHANNEL_ID: process.env.CHANNEL_ID || '',
    
    // Trading Configuration
    SYMBOL: process.env.SYMBOL || 'BTCUSDT',
    POSITION_SIZE: parseFloat(process.env.POSITION_SIZE) || 0.001,
    LEVERAGE: parseInt(process.env.LEVERAGE) || 10,
    STOP_LOSS_PERCENT: parseFloat(process.env.STOP_LOSS_PERCENT) || 2,
    TAKE_PROFIT_PERCENT: parseFloat(process.env.TAKE_PROFIT_PERCENT) || 3,
    
    // API Keys (keep these secret!)
    API_KEY: process.env.API_KEY || '',
    API_SECRET: process.env.API_SECRET || '',
    
    // Risk Management
    MAX_DAILY_LOSS: parseFloat(process.env.MAX_DAILY_LOSS) || 5, // percent
    MAX_POSITIONS: parseInt(process.env.MAX_POSITIONS) || 3,
    
    // Bot Settings
    POLL_INTERVAL_MS: parseInt(process.env.POLL_INTERVAL_MS) || 5000,
    LOG_LEVEL: process.env.LOG_LEVEL || 'info'
};