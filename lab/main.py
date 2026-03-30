import os
import argparse
import yaml
from dotenv import load_dotenv
from settings import Settings


def load_secrets_from_yaml(yaml_path: str = "secrets.yaml") -> None:
    try:
        with open(yaml_path, "r") as file:
            secrets = yaml.safe_load(file)
            for key, value in secrets.items():
                os.environ[key.upper()] = str(value)
    except FileNotFoundError:
        print(f"{yaml_path} not found")


def export_envs(environment: str = "dev") -> None:
    if environment == "dev":
        load_dotenv(".env.dev")
        os.environ["ENVIRONMENT"] = "dev"
    elif environment == "prod":
        load_dotenv(".env.prod")
        os.environ["ENVIRONMENT"] = "prod"
    elif environment == "test":
        load_dotenv(".env.test")
        os.environ["ENVIRONMENT"] = "test"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Load environment variables from specified.env file."
    )
    parser.add_argument(
        "--environment",
        type=str,
        default="dev",
        help="The environment to load (dev, test, prod)",
    )
    args = parser.parse_args()

    export_envs(args.environment)
    load_secrets_from_yaml()

    settings = Settings()

    print("APP_NAME: ", settings.APP_NAME)
    print("ENVIRONMENT: ", settings.ENVIRONMENT)
    print("API_KEY: ", settings.API_KEY)
    print("PASSWORD: ", settings.PASSWORD)
