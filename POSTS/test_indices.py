import yfinance as yf

nifty = yf.Ticker("^NSEI")
sensex = yf.Ticker("^BSESN")

nifty_data = nifty.history(period="5d")
sensex_data = sensex.history(period="5d")

print("NIFTY:")
print(nifty_data["Close"])

print("SENSEX:")
print(sensex_data["Close"])

def percentage_change(data):
    
    latest_close = data["Close"].iloc[-1]
    previous_close = data["Close"].iloc[-2]

    change = latest_close - previous_close
    percentage = (change / previous_close)*100
    
    return latest_close, change, percentage

def print_nifty_sensex_data(latest_close, change, percentage):
    # .2f rounds the number to 2 decimal places 
    print(f"{latest_close:.2f}")
    print(f"{change:+.2f} ({percentage:+.2f}%)")