from flask import Flask, render_template, request, redirect, url_for, send_file
from POSTS import views
from LATEST_NEWS import main 
from pathlib import Path
import os, datetime, json
from io import BytesIO

app = Flask(__name__)

gainers_url = 'https://www.moneycontrol.com/stocks/market-stats/top-gainers-nse'
losers_url = 'https://www.moneycontrol.com/stocks/market-stats/top-losers-nse'


@app.route('/posts')
def posts():
    gainers = views.read_from_csv('POSTS/files/gainers.csv')
    losers = views.read_from_csv('POSTS/files/losers.csv')
    indices = views.read_from_csv('POSTS/files/indices.csv')
    
    selected = views.read_from_json(main.SELECTION_BACKUP_FILE)
    headlines = selected.get("selected_national_headlines", [])
    
    data = {
            "business_headlines": [],
            "error_message": None
        }
    
    byte = main.get_financial_byte()
    
    date = datetime.date.today().strftime("%d %B %Y")
    
    context = {
        "gainers": gainers,
        "losers": losers,
        "date": date,
        "indices": indices,
        "headlines": headlines,
        "byte": byte,
    }
    
    return render_template('posts.html', **context)


# update button to manually update the market data
@app.route('/posts/update-market-data')
def update_market_data_button():
    views.update_market_data()
    main.update_finance_byte()
    main.generate_daily_news()
    
    return redirect(url_for('posts')) 
    # using render would require to pass all the data again


@app.route('/posts/download')
def download_post():

    poster_url = url_for('posts', _external=True)

    image = views.capture_poster(poster_url)

    date = datetime.date.today().strftime("%d %B %Y")

    return send_file(
        BytesIO(image),
        mimetype="image/png",
        as_attachment=True,
        download_name=f"CEV_Times_{date}.png"
    )
    
    
@app.route('/latest-news', methods=['GET', 'POST'])
def latest_news():
    data = {
        "business_headlines": [],
        "two_national_headlines": [],
        "world_headlines": [],
        "bulletin": {},
        "error_message": None
    }

    if request.method == 'POST':
        data = main.generate_daily_news()

    return render_template("latest_news.html", **data)


if __name__ == '__main__':
    app.run(debug=True, threaded=True)