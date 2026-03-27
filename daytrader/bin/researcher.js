#!/usr/bin/env node

const { Command } = require('commander');
const fs = require('fs');
const path = require('path');
const axios = require('axios');

const program = new Command();

program
  .name('researcher')
  .description('Researcher agent - performs market research and news analysis')
  .requiredOption('-m, --message <text>', 'Message to process')
  .option('-v, --verbose', 'Verbose output')
  .action(async (options) => {
    try {
      const logDir = path.join(process.env.HOME, '.openclaw/workspace/daytrader/logs');
      const logFile = path.join(logDir, 'researcher.log');
      
      // Ensure log directory exists
      if (!fs.existsSync(logDir)) {
        fs.mkdirSync(logDir, { recursive: true });
      }
      
      const timestamp = new Date().toISOString();
      const logEntry = `[${timestamp}] RESEARCHER: ${options.message}\n`;
      
      fs.appendFileSync(logFile, logEntry);
      
      if (options.verbose) {
        console.log(`Researcher processing: ${options.message}`);
      }
      
      // Simulate research
      if (options.message.includes('RESEARCH')) {
        const parts = options.message.split(' ');
        const symbol = parts[1];
        
        // Mock news data and market sentiment
        const news = [
          { title: `${symbol} announces strong Q3 earnings`, sentiment: 0.8 },
          { title: `Analysts upgrade ${symbol} price target`, sentiment: 0.6 },
          { title: `${symbol} faces supply chain challenges`, sentiment: -0.3 }
        ];
        
        // Mock market data
        const marketData = {
          symbol,
          price: 150.25,
          change: 2.35,
          changePercent: 1.59,
          volume: 2500000,
          marketCap: 2500000000
        };
        
        // Calculate overall sentiment
        const avgSentiment = news.reduce((sum, item) => sum + item.sentiment, 0) / news.length;
        
        const researchData = {
          symbol,
          timestamp,
          marketData,
          news,
          sentiment: avgSentiment,
          summary: `Overall sentiment for ${symbol} is ${avgSentiment > 0 ? 'positive' : 'negative'} based on recent news.`
        };
        
        // Save research
        const researchDir = path.join(process.env.HOME, '.opentrader/workspace/daytrader/data/research');
        if (!fs.existsSync(researchDir)) {
          fs.mkdirSync(researchDir, { recursive: true });
        }
        
        const researchFile = path.join(researchDir, `${symbol}_${timestamp.replace(/[:.]/g, '-')}.json`);
        fs.writeFileSync(researchFile, JSON.stringify(researchData, null, 2));
        
        fs.appendFileSync(logFile, `[${timestamp}] RESEARCH: ${symbol} - sentiment: ${avgSentiment.toFixed(2)}\n`);
        
        // Output result for next agent
        console.log(JSON.stringify({
          type: 'RESEARCH',
          symbol,
          sentiment: avgSentiment,
          marketData
        }));
      }
      
      process.exit(0);
    } catch (error) {
      console.error('Researcher error:', error.message);
      process.exit(1);
    }
  });

program.parse();