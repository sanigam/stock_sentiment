# 🔑 API Setup Guide

This guide will help you set up the required API keys for real data integration.

## Required APIs

### 1. 🔴 Reddit API (Free)
**Purpose**: Collect discussions from financial subreddits
**Cost**: Free
**Limits**: 1000 requests per 10 minutes

#### Setup Steps:
1. Go to https://www.reddit.com/prefs/apps
2. Click "Create App" or "Create Another App"
3. Fill in the form:
   - **Name**: Stock Sentiment App
   - **App type**: Select "script"
   - **Description**: AI stock sentiment analysis
   - **About URL**: Leave blank
   - **Redirect URI**: http://localhost:8080
4. Click "Create app"
5. Copy your credentials:
   - **Client ID**: The string under "personal use script"
   - **Client Secret**: The "secret" field

### 2. 🟡 FinHub API (Free Tier)
**Purpose**: Professional financial news and market data
**Cost**: Free tier available
**Limits**: 60 calls per minute, 1000 calls per day

#### Setup Steps:
1. Go to https://finnhub.io/register
2. Sign up with your email
3. Verify your email address
4. Log in to your dashboard
5. Copy your API key from the dashboard

### 3. 🟢 Yahoo Finance (No Setup Required)
**Purpose**: Stock prices and basic financial news
**Cost**: Completely free
**Limits**: No official limits (reasonable use)

#### Setup Steps:
No setup required! Uses the `yfinance` library.

## Environment Configuration

### Step 1: Copy Environment Template
```bash
cd stock-sentiment-app
cp .env.example .env
```

### Step 2: Edit .env File
Open the `.env` file and add your API keys:

```env
# Reddit API Configuration
REDDIT_CLIENT_ID=your_client_id_here
REDDIT_CLIENT_SECRET=your_client_secret_here
REDDIT_USER_AGENT=StockSentimentApp/1.0

# FinHub API Configuration
FINNHUB_API_KEY=your_finnhub_api_key_here

# Optional: Redis for caching (if you have Redis installed)
REDIS_URL=redis://localhost:6379/0

# App Configuration
DEBUG=False
LOG_LEVEL=INFO
CACHE_TTL=3600
```

### Step 3: Verify Setup
Run the test script to verify your API setup:
```bash
python test_real_apis.py
```

## API Usage Details

### Reddit API
- **Rate Limits**: 1000 requests per 10 minutes
- **Data Collected**: Posts and comments from r/stocks, r/investing, etc.
- **Fallback**: App works without Reddit API, just with reduced data

### FinHub API
- **Rate Limits**: 60 requests per minute (free tier)
- **Data Collected**: Company news, market news, analyst recommendations
- **Fallback**: App works without FinHub API, just with reduced data

### Yahoo Finance
- **Rate Limits**: No official limits (be reasonable)
- **Data Collected**: Stock prices, company news, financial data
- **Reliability**: Most reliable source, always works

## Testing Your Setup

### 1. Test Individual APIs
```python
# Test Reddit API
from src.data_collectors import RedditCollector
collector = RedditCollector({'enabled': True, 'subreddits': ['stocks']})
# Should work if credentials are correct

# Test FinHub API
from src.data_collectors import FinHubCollector
collector = FinHubCollector({'enabled': True})
# Should work if API key is correct

# Test Yahoo Finance (always works)
from src.data_collectors import YahooFinanceCollector
collector = YahooFinanceCollector({'enabled': True})
```

### 2. Test Full Application
```bash
streamlit run app.py
```

## Troubleshooting

### Common Issues

#### Reddit API Issues
- **"Invalid client_id"**: Double-check your client ID
- **"Invalid client_secret"**: Double-check your client secret
- **Rate limit errors**: Wait a few minutes and try again

#### FinHub API Issues
- **"Invalid API key"**: Verify your API key from the dashboard
- **Rate limit exceeded**: Wait 1 minute between requests
- **No data returned**: Some symbols might not have recent news

#### General Issues
- **Import errors**: Make sure you installed requirements: `pip install -r requirements.txt`
- **Environment variables not loaded**: Restart the application after editing .env
- **Caching issues**: Clear cache by restarting the app

### Debugging Tips

1. **Enable Debug Mode**: Set `DEBUG=True` in your .env file
2. **Check Logs**: Look at console output for error messages
3. **Test Individual Components**: Use the test script to isolate issues
4. **Start Simple**: Test with just Yahoo Finance first, then add other APIs

## Performance Tips

### 1. Optimize API Usage
```python
# Use caching to reduce API calls
# The app automatically caches results for 5 minutes

# Limit the number of stocks in your portfolio
# More stocks = more API calls = slower performance
```

### 2. Redis Caching (Optional)
For better performance with multiple users:
```bash
# Install Redis
brew install redis  # macOS
# sudo apt-get install redis-server  # Ubuntu

# Start Redis
redis-server

# Update .env
REDIS_URL=redis://localhost:6379/0
```

### 3. Rate Limit Management
- The app automatically handles rate limits
- Staggers requests to avoid hitting limits
- Falls back gracefully when limits are exceeded

## Security Notes

⚠️ **Important Security Tips**:
1. **Never commit .env file to git** (it's in .gitignore)
2. **Keep API keys private** - don't share them
3. **Regenerate keys if compromised**
4. **Use environment variables in production**

## Next Steps

Once your APIs are set up:
1. Run `streamlit run app.py`
2. Add some stock symbols to your portfolio
3. Watch real sentiment analysis in action!
4. Check the data sources toggle to see which APIs are working

## Support

If you need help:
1. Check the troubleshooting section above
2. Run `python test_real_apis.py` to diagnose issues
3. Check the application logs for detailed error messages
4. Ensure all requirements are installed: `pip install -r requirements.txt`