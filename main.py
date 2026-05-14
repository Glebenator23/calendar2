import os
import calendar_api
from flask import Flask

app = Flask(__name__)
app.config["SECRET_KEY"] = "secret_key"

def main():
    port = int(os.environ.get("PORT", 5000))
    app.register_blueprint(calendar_api.blueprint)
    app.run(host='0.0.0.0', port=port)


if __name__ == '__main__':
    main()
