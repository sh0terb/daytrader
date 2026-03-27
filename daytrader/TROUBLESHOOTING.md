# Trading Bot Setup - Troubleshooting Guide

## 🚨 Critical Issue: Invalid API Credentials

All your services are failing to start because the `.env` file contains **placeholder API credentials** instead of real ones.

### The Problem

Your `.env` file currently has:
```
ALPACA_API_KEY=PKYOURACTUALKEYHERE
ALPACA_SECRET_KEY=SKYOURACTUALSECRETHERE
```

These are placeholder values that need to be replaced with actual Alpaca API credentials.

### How to Fix

#### Option 1: Use the Interactive Script (Recommended)

Run the credential update script:

```bash
cd /home/sh0ter/.openclaw/workspace/daytrader
./update_credentials.sh
```

This script will:
- Prompt you for your actual API key and secret
- Validate the input format
- Create a backup of your current `.env` file
- Update the credentials safely

#### Option 2: Manual Edit

Edit the `.env` file directly:

```bash
nano /home/sh0ter/.openclaw/workspace/daytrader/.env
```

Replace:
- `PKYOURACTUALKEYHERE` with your actual Alpaca paper API key (starts with `PK`)
- `SKYOURACTUALSECRETHERE` with your actual Alpaca paper API secret (starts with `SK`)

#### Option 3: Command Line Update

```bash
cd /home/sh0ter/.openclaw/workspace/daytrader
# Backup first
cp .env .env.backup

# Update credentials (replace with your actual keys)
sed -i 's/PKYOURACTUALKEYHERE/YOUR_ACTUAL_API_KEY/' .env
sed -i 's/SKYOURACTUALSECRETHERE/YOUR_ACTUAL_SECRET_KEY/' .env
```

### Getting Your Alpaca API Credentials

1. **Sign up for Alpaca**:
   - Go to https://alpaca.markets
   - Create an account (paper trading is free)

2. **Generate API Keys**:
   - Log in to your Alpaca dashboard
   - Navigate to "Paper Trading" or "Live Trading" section
   - Click "Generate API Key"
   - **Important**: Copy both the API key and secret immediately - the secret is only shown once!

3. **Key Format**:
   - Paper API keys start with `PK` (e.g., `PKA1B2C3D4E5F6G7H8I9`)
   - Paper API secrets start with `SK` (e.g., `SKA1B2C3D4E5F6G7H8I9J0K1L2M3N4`)

### Validate Your Credentials

Before restarting services, test your credentials:

```bash
cd /home/sh0ter/.openclaw/workspace/daytrader
python3 validate_credentials.py
```

This will:
- Check if credentials are properly set
- Test connection to Alpaca Trading API
- Test connection to Alpaca Market Data API
- Show your account information if successful

### Restart Services

After updating credentials and validating them:

```bash
docker-compose restart
```

Then monitor the logs:

```bash
# Monitor all services
docker-compose logs -f

# Monitor specific services
docker-compose logs -f oms
docker-compose logs -f market_data
```

### Expected Behavior After Fix

Once credentials are correct, you should see:

- **OMS Service**: Successfully connects to Alpaca API, starts order management
- **Market Data Service**: Successfully fetches market data
- **Risk Manager**: Successfully monitors positions
- **Execution Engine**: Successfully places and manages orders
- **Strategy Engine**: Successfully runs trading strategies

### Additional Troubleshooting

If you still have issues after updating credentials:

1. **Check API Limits**: Ensure your Alpaca account has sufficient API rate limits
2. **Paper vs Live**: Make sure you're using paper trading credentials for paper trading URL
3. **Network Issues**: Verify your server can reach `https://paper-api.alpaca.markets`
4. **Log Files**: Check detailed logs in the `logs/` directory

### Security Best Practices

- **Never** commit your `.env` file to version control
- **Always** use paper trading keys for testing
- **Rotate** your API keys regularly
- **Never** share your API secret
- **Use** environment variables or secure vaults in production

### Support

If you continue to have issues:

1. Run the validation script and share the output (without credentials)
2. Check service-specific logs in the `logs/` directory
3. Verify Docker containers are running: `docker-compose ps`
4. Test network connectivity: `curl -I https://paper-api.alpaca.markets`

---

## Current Service Status

Based on the logs, all services are currently in a restart loop due to authentication failures. Once you update the credentials, all services should start successfully.

**Priority**: 🔴 HIGH - This is blocking all trading operations
**Estimated Fix Time**: 5-10 minutes
**Complexity**: Low - Simple credential update