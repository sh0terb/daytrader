#!/usr/bin/env node

const { Command } = require('commander');
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const program = new Command();

program
  .name('executor')
  .description('Executor agent - executes trading commands and manages portfolio')
  .requiredOption('-m, --message <text>', 'Message to process')
  .option('-v, --verbose', 'Verbose output')
  .action(async (options) => {
    try {
      const logDir = path.join(process.env.HOME, '.openclaw/workspace/daytrader/logs');
      const logFile = path.join(logDir, 'executor.log');
      
      // Ensure log directory exists
      if (!fs.existsSync(logDir)) {
        fs.mkdirSync(logDir, { recursive: true });
      }
      
      const timestamp = new Date().toISOString();
      const logEntry = `[${timestamp}] EXECUTOR: ${options.message}\n`;
      
      fs.appendFileSync(logFile, logEntry);
      
      if (options.verbose) {
        console.log(`Executor processing: ${options.message}`);
      }
      
      // Simulate execution logic
      if (options.message.includes('BUY') || options.message.includes('SELL')) {
        // Parse trading command
        const parts = options.message.split(' ');
        const action = parts[0];
        const symbol = parts[1];
        const quantity = parts[2];
        
        // Update portfolio
        const portfolioPath = path.join(process.env.HOME, '.openclaw/workspace/daytrader/data/portfolio.json');
        let portfolio = { cash: 100000, positions: {} };
        
        if (fs.existsSync(portfolioPath)) {
          portfolio = JSON.parse(fs.readFileSync(portfolioPath, 'utf8'));
        }
        
        // Simple mock execution
        const price = 150; // Mock price
        const cost = price * parseInt(quantity);
        
        if (action === 'BUY' && portfolio.cash >= cost) {
          portfolio.cash -= cost;
          portfolio.positions[symbol] = (portfolio.positions[symbol] || 0) + parseInt(quantity);
          fs.writeFileSync(portfolioPath, JSON.stringify(portfolio, null, 2));
          fs.appendFileSync(logFile, `[${timestamp}] EXECUTED: ${action} ${quantity} ${symbol} @ $${price}\n`);
        } else if (action === 'SELL' && portfolio.positions[symbol] >= parseInt(quantity)) {
          portfolio.cash += cost;
          portfolio.positions[symbol] -= parseInt(quantity);
          if (portfolio.positions[symbol] === 0) {
            delete portfolio.positions[symbol];
          }
          fs.writeFileSync(portfolioPath, JSON.stringify(portfolio, null, 2));
          fs.appendFileSync(logFile, `[${timestamp}] EXECUTED: ${action} ${quantity} ${symbol} @ $${price}\n`);
        }
      }
      
      process.exit(0);
    } catch (error) {
      console.error('Executor error:', error.message);
      process.exit(1);
    }
  });

program.parse();