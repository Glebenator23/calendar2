import flask
import os
import json
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date, timedelta

blueprint = flask.Blueprint(
    'calendar_api',
    __name__,
    template_folder='templates'
)


def load_users():
    if not os.path.exists("users.json"):
        return {}
    
    with open("users.json", "r", encoding="utf-8") as file:
        return json.load(file)

def save_users(users):
    with open("users.json", "w", encoding="utf-8") as file:
        json.dump(users, file, ensure_ascii=False, indent=4)


def load_events():
    if not os.path.exists("events.json"):
        return {}

    with open("events.json", "r", encoding="utf-8") as file:
        return json.load(file)

def save_events(events):
    with open("events.json", "w", encoding="utf-8") as file:
        json.dump(events, file, ensure_ascii=False, indent=4)


def is_authorized():
    return flask.session.get("authorized", False)


@blueprint.route('/')
def base():
    authorized = flask.session.get("authorized", False)

    if authorized:
        return flask.redirect("/calendar/")
    else:
        return flask.redirect("/register/")

@blueprint.route("/register/", methods=["GET", "POST"])
def register():
    flask.session.permanent = True    
    error = ""

    if flask.request.method == "POST":
        username = flask.request.form.get("username", "").strip()
        password = flask.request.form.get("password", "")

        if not username or not password:
            error = "Заполни логин и пароль"
        else:
            users = load_users()

            if username in users:
                error = "Такой пользователь уже существует"
            else:
                users[username] = generate_password_hash(password)
                save_users(users)

                flask.session["authorized"] = True
                flask.session["username"] = username

                return flask.redirect("/calendar/")
    return flask.render_template("register.html", error=error)

@blueprint.route("/login/", methods=["GET", "POST"])
def login():
    flask.session.permanent = True
    error = ""

    if flask.request.method == "POST":
        username = flask.request.form.get("username", "").strip()
        password = flask.request.form.get("password", "")

        if not username or not password:
            error = "Заполни логин и пароль"
        else:
            users = load_users()

            if username in users and check_password_hash(users[username], password):
                flask.session["authorized"] = True
                flask.session["username"] = username

                return flask.redirect("/calendar/")
            else:
                error = "Неверный логин или пароль"
    
    return flask.render_template("login.html", error=error)

@blueprint.route("/calendar/")
def calendar():
    if not is_authorized():
        return flask.redirect("/login/")

    username = flask.session.get("username")

    all_events = load_events()
    user_events = all_events.get(username, [])
    user_events.sort(key=lambda event: event["date"])

    today = date.today()

    try:
        week_offset = int(flask.request.args.get("week", 0))
    except ValueError:
        week_offset = 0

    start_week = today - timedelta(days=today.weekday()) + timedelta(weeks=week_offset)
    month_names = [
        "Январь", "Февраль", "Март", "Апрель",
        "Май", "Июнь", "Июль", "Август",
        "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
    ]

    calendar_title = f"{month_names[start_week.month - 1]} {start_week.year}"

    week_days = []
    for i in range(7):
        current_day = start_week + timedelta(days=i)
        week_days.append({
            "date": current_day.strftime("%Y-%m-%d"),
            "day": current_day.day,
            "weekday": ["ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "ВС"][i],
            "is_today": current_day == today
        })
    
    hours = list(range(0, 24))

    events_by_hour = {}
    all_day_events = {}

    for event in user_events:
        event_date = event.get("date")
        event_time = event.get("time", "")

        if not event_date:
            continue

        if event_time:
            try:
                event_hour = int(event_time.split(":")[0])
            except:
                event_hour = 0

            if event_date not in events_by_hour:
                events_by_hour[event_date] = {}

            if event_hour not in events_by_hour[event_date]:
                events_by_hour[event_date][event_hour] = []

            events_by_hour[event_date][event_hour].append(event)

        else:
            if event_date not in all_day_events:
                all_day_events[event_date] = []

            all_day_events[event_date].append(event)

    return flask.render_template(
        "calendar.html",
        username=username,
        events=user_events,
        week_days=week_days,
        hours=hours,
        events_by_hour=events_by_hour,
        all_day_events=all_day_events,
        previous_week=week_offset - 1,
        next_week=week_offset + 1,
        calendar_title=calendar_title
    )

@blueprint.route("/add_event/", methods=["GET", "POST"])
def add_event():
    if not is_authorized():
        return flask.redirect("/login/")

    if flask.request.method == "POST":
        title = flask.request.form.get("title", "").strip()
        date = flask.request.form.get("date", "")
        time = flask.request.form.get("time", "")
        description = flask.request.form.get("description", "").strip()

        if title and date:
            username = flask.session.get("username")
            all_events = load_events()

            if username not in all_events:
                all_events[username] = []

            new_event = {
                "id": len(all_events[username]) + 1,
                "title": title,
                "date": date,
                "time": time,
                "description": description
            }

            all_events[username].append(new_event)
            save_events(all_events)

            return flask.redirect("/calendar/")

    return flask.render_template("add_event.html")

@blueprint.route("/delete_event/<int:event_id>/")
def delete_event(event_id):
    if not is_authorized():
        return flask.redirect("/login/")

    username = flask.session.get("username")
    all_events = load_events()

    if username in all_events:
        all_events[username] = [
            event for event in all_events[username]
            if event["id"] != event_id
        ]

        save_events(all_events)

    return flask.redirect("/calendar/")

@blueprint.route("/logout/")
def logout():
    flask.session.clear()
    return flask.redirect("/login/")