# SWAP Motivation 实验

## 实验环境配置
### Host端
#### 项目依赖
本项目使用``uv``管理依赖，如何安装``uv``请参考[uv](https://docs.astral.sh/uv/getting-started/installation/)的文档。
```bash
# 同步依赖
uv sync
```
#### 配置文件
- config/models.yml: 待测试的模型配置文件，(**需要重新填写模型在remote端上的路径**)
- config/remote.yml: 连接remote端的配置文件
  - host port passwd user: ssh连接所需的信息 （**需要修改**）
  - base_dir tool_dir: remote端工具所处的位置 （**需要修改**）
  - cgroup_dir: 所需cgroup的根目录 （看情况）
### Remote端
需要在{base_dir}下创建脚本，并赋予执行权限：
```bash
#!/usr/bin/bash
sudo sync && sudo sh -c "echo 3 > /proc/sys/vm/drop_caches"

proc=$$
limit_bytes=$1
cgroup_mem_path=/sys/fs/cgroup/memory/test # cgroup的路径，和Host端保持一直
llama_path=/home/yang/project/mem-monitor/tools/llama-bench # llama-bench的路径
model=$2
pp=$3
tg=$4
mmap=$5

sudo mkdir -p $cgroup_mem_path

echo "$proc"

if [ $limit_bytes -gt 0 ]; then
  sudo sh -c "echo $proc > $cgroup_mem_path/cgroup.procs" && {
    # echo $limit_bytes | sudo tee $cgroup_mem_path/memory.limit_in_bytes
    sudo sh -c "echo $limit_bytes > $cgroup_mem_path/memory.limit_in_bytes"
  } || {
    echo error
    exit
  }
fi
read
# $llama_path/llama-cli -m $model -p 'hello'
$llama_path -m $model -p $pp -n $tg -o jsonl -mmp $mmap
```
在{base_dir}/{tool_dir}下存放``mem-info``和``llama-bench``两个工具，并赋予执行权限。``mem-info``工具用于获取当前进程的内存信息，``llama-bench``用于测试模型性能。``mem-info``在[这里](https://github.com/yanghl12138/mem-info)下载，``llama-bench``参考llama.cpp文档，后端选择**BLAS**。
#### 注意事项
1. swap分区，禁用zram
2. 免密sudo
3. cpu调频
## 如何运行
一切准备妥当之后，运行以下命令即可：
```bash
uv run main.py
```