# Stock Sentiment Analysis App

A comprehensive AI-powered application for stock buy/sell recommendations based on sentiment analysis from multiple free data sources.

## Features

- **Multi-Source Data Collection**: Reddit, Yahoo Finance, FinHub
- **Advanced Sentiment Analysis**: FinBERT model for financial text
- **Portfolio Management**: Track multiple stocks simultaneously
- **Trend Analysis**: Historical sentiment patterns and momentum
- **Risk Assessment**: Confidence intervals and data quality metrics
- **Interactive Dashboard**: Real-time updates with Streamlit

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd stock-sentiment-app
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure API keys:
   - Edit `.env` file and add your API keys (see Configuration section below)
   - The app uses `config/config.yaml` for settings (already configured)

## Configuration

Create a `.env` file in the root directory:
```
# Reddit API (free)
REDDIT_CLIENT_ID=your_reddit_client_id
REDDIT_CLIENT_SECRET=your_reddit_client_secret

# FinHub API (free tier)
FINNHUB_API_KEY=your_finnhub_api_key

# Optional: Logging level
LOG_LEVEL=INFO
```

## Usage

1. Start the Streamlit application:
```bash
streamlit run app.py
```

2. Open your browser to `http://localhost:8501`

3. Enter stock symbols and configure your portfolio

## Architecture

```
├── app.py                 # Main Streamlit application
├── src/
│   ├── data_collectors/   # Data source implementations
│   ├── sentiment/         # Sentiment analysis engine
│   ├── recommendation/    # Buy/sell recommendation logic
│   └── utils/            # Utility functions
├── config/               # Configuration files
└── data/                # Cached data and models
```

## Disclaimer

This application is for educational and research purposes only. It should not be considered as financial advice. Always do your own research and consult with qualified financial advisors before making investment decisions.

## License

MIT License - see LICENSE file for details# stock_sentiment
