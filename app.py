from flask import Flask, render_template, request, redirect, session
from flask_sqlalchemy import SQLAlchemy
import requests


app = Flask(__name__)
app.secret_key = "secret123"


app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///weatherapp.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# 🔥 Multiple API Keys Added
API_KEYS = [
    "f6c133e43cbf801ef65ef80cd82155c1",
    "8233ad58721d8a988b15fdc9539a0b6d",
    "ea35164538fdc2c68776b3b20e6dffc0",
    "7357d24c3a15591316fe25394380693d",
    "e05d0ae340dd779519bc3c174c40789a"
]

# 🔁 Function to try all keys
def get_weather(city):
    for key in API_KEYS:
        try:
            url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={key}&units=metric"
            res = requests.get(url).json()

            if res.get("cod") == 200:
                return res
        except:
            continue
    return None


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    password = db.Column(db.String(100))
    role = db.Column(db.String(20), default='user')


class SavedCity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    city = db.Column(db.String(100))



@app.route('/', methods=['GET', 'POST'])
def home():
    weather = None

    if request.method == 'POST':
        city = request.form['city']
        weather = get_weather(city)   # ✅ changed

    return render_template('home.html', weather=weather)



@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user = User(
            name=request.form['name'],
            email=request.form['email'],
            password=request.form['password']
        )
        db.session.add(user)
        db.session.commit()
        return redirect('/login')

    return render_template('register.html')



@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(
            email=request.form['email'],
            password=request.form['password']
        ).first()

        if user:
            session['user_id'] = user.id
            return redirect('/dashboard')

    return render_template('login.html')



@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')

    weather = None
    alert = None

    if request.method == 'POST':
        city = request.form['city']

        weather = get_weather(city)   # ✅ changed

        # Alerts
        if weather and 'main' in weather:
            temp = weather['main']['temp']
            condition = weather['weather'][0]['main'].lower()

            if temp > 30:
                alert = "🔥 Heat Alert! Stay hydrated!"
            elif temp < 10:
                alert = "❄ Cold Alert! Wear warm clothes!"
            elif "rain" in condition:
                alert = "🌧 Rain Alert! Carry an umbrella!"
            elif "storm" in condition or "thunderstorm" in condition:
                alert = "⚠ Storm Alert! Stay indoors!"

        # Save city
        new_city = SavedCity(user_id=session['user_id'], city=city)
        db.session.add(new_city)
        db.session.commit()

    # Fetch saved cities
    saved = SavedCity.query.filter_by(user_id=session['user_id']).all()

    return render_template('dashboard.html', weather=weather, saved=saved, alert=alert)



@app.route('/admin')
def admin():
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])

    if user.role != 'admin':
        return "Access Denied ❌"

    users = User.query.all()

    # Most searched cities
    cities = db.session.query(
        SavedCity.city,
        db.func.count(SavedCity.city)
    ).group_by(SavedCity.city).order_by(
        db.func.count(SavedCity.city).desc()
    ).limit(5).all()

    return render_template('admin.html', users=users, cities=cities)



@app.route('/delete_user/<int:id>')
def delete_user(id):
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])

    if user.role != 'admin':
        return "Access Denied ❌"

    delete_user = User.query.get(id)
    if delete_user:
        db.session.delete(delete_user)
        db.session.commit()

    return redirect('/admin')


@app.route('/compare', methods=['GET', 'POST'])
def compare():
    weather_data = []
    error = None

    if request.method == 'POST':
        cities = request.form.get('cities')

        if cities:
            city_list = cities.split(',')

            for city in city_list:
                city = city.strip()

                if city == "":
                    continue

                res = get_weather(city)   # ✅ changed

                if res:
                    weather_data.append(res)
                else:
                    error = f"City not found: {city}"

    return render_template('compare.html', weather_data=weather_data, error=error)



@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')



if __name__ == "__main__":
    with app.app_context():
        db.create_all()   # creates tables in sqllite
    app.run(debug=True)