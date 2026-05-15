from backend.app import create_app
from backend.demo_data import seed_demo_data


def main():
    app = create_app()
    with app.app_context():
        result = seed_demo_data()
        print(result)


if __name__ == "__main__":
    main()
