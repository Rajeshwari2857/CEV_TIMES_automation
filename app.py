from flask import Flask, render_template, request, redirect, url_for, send_file
from POSTS import views
from LATEST_NEWS import main 
import datetime, time
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor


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

    start = time.perf_counter()

    # Threading allows parallelism of code, since extracting market data and summarising news bulletins are two separate functions, they can run parallel instead of one after another
    with ThreadPoolExecutor(max_workers=2) as executor:

        market_task = executor.submit(views.update_market_data)
        # submits the data to ThreadPoolExecutor
        news_task = executor.submit(main.generate_daily_news)
        # since we are passing the functions directly to the executor, instead of calling them, we dont use parenthesis

        market_task.result()
        news_task.result()

    print(f"Total update time: {time.perf_counter() - start:.2f}s")

    return redirect(url_for('posts'))
    # using render would require to pass all the data again in the form of dictionary the way we did for posts function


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
    
    selected = main.read_json_file(
        main.SELECTION_BACKUP_FILE
    ) or {}

    national = selected.get("selected_national_headlines", [])
    
    data = {
        "business_headlines": national,
        "two_national_headlines": main.get_two_national_headlines(national),
        "world_headlines": selected.get("selected_international_headlines", []),
        "bulletin": main.read_json_file(main.BULLETIN_FILE) or {},
        "error_message" : None,
    }
    
    if request.method == 'POST':
        result = main.generate_daily_news()

    return render_template("latest_news.html", **data)


if __name__ == '__main__':
    app.run(debug=True, threaded=True)