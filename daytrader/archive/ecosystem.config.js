// pm2 ecosystem config for DayTrader system
// Usage: pm2 start ecosystem.config.js
//        pm2 save && pm2 startup
module.exports = {
  apps: [
    {
      name: 'daytrader-watcher',
      script: '/home/sh0ter/.openclaw/workspace/daytrader/scripts/price_watcher.py',
      interpreter: '/home/sh0ter/.openclaw/workspace/daytrader/venv/bin/python3',
      cwd: '/home/sh0ter/.openclaw/workspace/daytrader',
      watch: false,
      autorestart: true,
      restart_delay: 5000,
      max_restarts: 20,
      min_uptime: '10s',
      log_file: '/home/sh0ter/.openclaw/workspace/daytrader/logs/watcher-pm2.log',
      error_file: '/home/sh0ter/.openclaw/workspace/daytrader/logs/watcher-pm2-err.log',
      out_file: '/home/sh0ter/.openclaw/workspace/daytrader/logs/watcher-pm2-out.log',
      time: true,
      env: {
        PYTHONUNBUFFERED: '1',
      }
    }
  ]
};
