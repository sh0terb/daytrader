# DayTrader Port Configuration

## Overview

The **Port Config** system allows you to easily migrate your DayTrader configuration between installations, create backups, and share configurations (with sanitized credentials).

## Files Created

### 1. `config/port_config.json` (Full Configuration)
- **Contains**: All settings including API credentials
- **Use for**: Personal backups, migrating between your own machines
- **Security**: **KEEP THIS FILE PRIVATE** - it contains sensitive API keys

### 2. `config/port_config.SANITIZED.json` (Shareable Configuration)
- **Contains**: All settings EXCEPT credentials (replaced with placeholders)
- **Use for**: Sharing configurations, version control, documentation
- **Security**: Safe to share publicly

## Usage

### Creating a Port Config from Current Installation

```bash
# The port config files are automatically generated
# and kept in the config/ directory
```

### Migrating to a New Installation

1. **Copy the full port config** to your new installation:
```bash
cp config/port_config.json /new/installation/config/
```

2. **Load the configuration** (implementation depends on your setup):
```python
# Example loader
import json

with open('config/port_config.json', 'r') as f:
    config = json.load(f)

# Use config['exchanges']['alpaca']['api_key']
# Use config['risk_management']['stop_loss_percent']
```

3. **Update file paths** if needed:
```bash
# Edit the file_paths section in port_config.json
# to match your new installation directory
```

### Environment Variable Override

Sensitive fields can be overridden using environment variables:

```bash
export DAYTRADER_ALPACA_API_KEY="your_actual_key"
export DAYTRADER_ALPACA_API_SECRET="your_actual_secret"
export DAYTRADER_BINANCE_API_KEY="your_actual_key"
export DAYTRADER_BINANCE_API_SECRET="your_actual_secret"
export DAYTRADER_FINNHUB_API_KEY="your_actual_key"
export DAYTRADER_DISCORD_WEBHOOK_URL="your_actual_webhook"
```

### Configuration Structure

```json
{
  "account_settings": { /* Account and trading limits */ },
  "risk_management": { /* Stop loss, take profit, circuit breakers */ },
  "position_sizing": { /* Position size rules */ },
  "order_parameters": { /* Order types and TIF */ },
  "exchanges": { /* API credentials for each exchange */ },
  "data_providers": { /* Market data API keys */ },
  "discord": { /* Discord bot and webhook settings */ },
  "database": { /* Database path */ },
  "file_paths": { /* Directory structure */ },
  "current_state": { /* Holdings and pending orders */ }
}
```

## Security Best Practices

1. **Never commit `port_config.json` to version control**
   - Add to `.gitignore`:
   ```
   config/port_config.json
   *.key
   *.secret
   .env
   ```

2. **Use the sanitized version for sharing**
   ```bash
   cp config/port_config.SANITIZED.json shared_config.json
   # Share shared_config.json
   ```

3. **Rotate API keys** after sharing configs (even sanitized ones)

4. **Use environment variables** in production

5. **Encrypt backups** containing the full config:
   ```bash
   gpg --cipher-algo AES256 --compress-algo 1 --symmetric config/port_config.json
   ```

## Updating the Port Config

When you change settings in individual config files:

```bash
# Regenerate port config (custom script needed)
# This would consolidate:
# - config/trading_config.json
# - .env
# - state/holdings.json
# - state/orders.json
```

## Backup Strategy

```bash
# Create dated backup
BACKUP_DATE=$(date +%Y%m%d_%H%M%S)
cp config/port_config.json backups/port_config_${BACKUP_DATE}.json

# Create encrypted backup
gpg --output backups/port_config_${BACKUP_DATE}.json.gpg \
   --symmetric config/port_config.json
```

## Troubleshooting

### Missing Configuration Values
- Check that all `YOUR_*` placeholders are replaced with actual values
- Verify environment variables are properly exported
- Ensure JSON syntax is valid

### Path Issues
- Update all paths in `file_paths` section when migrating
- Use absolute paths or `~` for home directory

### API Authentication Failures
- Verify API keys are correct and not expired
- Check if paper/testnet mode matches your credentials
- Ensure exchange-specific settings are properly configured

## Support

For issues or questions about the port config system, please refer to the main DayTrader documentation.