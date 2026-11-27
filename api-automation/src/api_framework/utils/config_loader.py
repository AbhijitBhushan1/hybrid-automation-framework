import yaml
from pathlib import Path


def load_config(environment:str="qa"):
    config_path=(
        Path(__file__).resolve().parent.parent
        /"config"
        /f"{environment}.yaml")

    with open(config_path,"r") as file:
        config=yaml.safe_load(file)

    return config

    
