import orjson
from pathlib import Path
import os
import polars as pl

def statistics(path: Path):
    meta = pl.read_json(path / 'meta.json')
    latency = pl.read_parquet(path / 'lantency.parquet')
    memory_cgrp = pl.read_parquet(path / 'memory_cgrp.parquet')
    memory_proc = pl.read_parquet(path / 'memory_proc.parquet')
    df = meta.hstack(latency.select('model_size', 'model_n_params', 'avg_ts'))\
        .hstack(memory_proc.select('size', 'resident', 'vmsize', 'vmrss', 
                                   (pl.col('memtotal') - pl.col('memavailable')).alias('mem_usage'), 
                                   (pl.col('swaptotal') - pl.col('swapfree')).alias('swap_usage'), 'maped').max())\
        .hstack(memory_cgrp.select('memory_usage', 'memory_kmem_usage', 
                                   (pl.col('memory_memsw_usage') - pl.col('memory_usage')).alias('mem_sw_usage')).max())
    return df

if __name__ == '__main__':
    results_dir = Path('results')
    dirs =  results_dir.glob("./*/*/*")
    df : pl.DataFrame = pl.concat([statistics(d) for d in dirs])
    df.write_excel('results.xlsx')