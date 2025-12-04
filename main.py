import logging
import yaml
from pathlib import Path
from remote import Remote
from itertools import product
import orjson
import polars as pl

def read_yaml(file_path):
    with open(file_path, 'r') as file:
        config = yaml.safe_load(file)
    return config

def load_config(config_dir : Path):
    config = {}
    for file in config_dir.glob('*'):
        if file.suffix == '.yaml' or file.suffix == '.yml':
            config.update(read_yaml(file))
    return config

def main():
    config = load_config(Path('config'))
    print(config)
    remote = Remote(config['remote_config'])
    test_args = [{"pp": 512, "tg": 0, "mmap": 0}, {"pp": 0, "tg": 128, "mmap": 0},
                 {"pp": 512, "tg": 0, "mmap": 1}, {"pp": 0, "tg": 128, "mmap": 1}]
    memory_limit_ratios = [0.75, 0.5, 0.25]
    
    results_dir = Path("results")
    results_dir.mkdir(exist_ok=True)
    
    mem_max = 32 * 1024 ** 3
    for model, test in product(config['models'], test_args):
        save_dir : Path = results_dir / model['name'] / f"pp{test['pp']}_tg{test['tg']}_mmap{test['mmap']}"
        save_dir.mkdir(parents=True, exist_ok=True)
        meta_info = {
            'model': model["name"],
            'pp': test['pp'],
            'tg': test['tg'],
            'mmap': test['mmap'],
            'mem_limit': mem_max,
        }
        sub_dir = save_dir / "100"
        sub_dir.mkdir(parents=True, exist_ok=True)
        with open(sub_dir / "meta.json", 'w') as f:
            f.write(orjson.dumps(meta_info).decode())
        res = remote.test_model(
            mem_limit=mem_max,
            model_path=model['path'],
            pp=test['pp'],
            tg=test['tg'],
            mmap=test['mmap'],
        )
        for name, df in res.items():
            df.write_parquet(sub_dir /f"{name}.parquet")
        
        memory_cgrp = res["memory_cgrp"]
        highest_memory_usage = memory_cgrp['memory_usage'].max()
        
        for memory_limit_ratio in memory_limit_ratios:
            sub_dir = save_dir / f"{int(memory_limit_ratio * 100)}"
            sub_dir.mkdir(parents=True, exist_ok=True)
            mem_limit = int(memory_limit_ratio * highest_memory_usage)
            meta_info = {
                'model': model["name"],
                'pp': test['pp'],
                'tg': test['tg'],
                'mmap': test['mmap'],
                'mem_limit': mem_limit,
            }
            logging.info(f"Testing {meta_info}")
            with open(sub_dir / "meta.json", 'w') as f:
                f.write(orjson.dumps(meta_info).decode())
            res = remote.test_model(
                mem_limit=mem_limit,
                model_path=model['path'],
                pp=test['pp'],
                tg=test['tg'],
                mmap=test['mmap'],
            )
            for name, df in res.items():
                df.write_parquet(sub_dir / f"{name}.parquet")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
