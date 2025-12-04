import paramiko
from pathlib import Path
import logging
import threading
import orjson
from polars import time
from project_types import *
import polars as pl
import queue
import time

from project_types import MemCgrpInfo

def ssh_connect(host, port, user, password):
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(host, port, user, password)
    return ssh

class Remote:
    def __init__(self, config: RemoteConfig):
        self.ssh = ssh_connect(host=config['host'], 
                               port=config['port'], 
                               user=config['user'], 
                               password=config.get('password', None))
        self.base_dir = Path(config['base_dir'])
        self.tool_dir = self.base_dir / config['tool_dir']
        self.cgroup_dir = Path(config['cgroup_dir'])
    
    def __del__(self):
        self.ssh.close()
        
    def demo_test(self):
        cmd = self.tool_dir / 'demo.sh'
        logging.info(f'cmd: {cmd}')
        stdin, stdout, stderr = self.ssh.exec_command(f'{cmd}')
        for _ in range(2):
            line = stdout.readline()
            msg = orjson.loads(line)
            print(msg)
            stdin.write('\n')
        
        while (line := stdout.readline()):
            msg = orjson.loads(line)
            print(msg)
        
    def monitor_mem(self, pid : int, limits = None, interval = 500):
        cmd = f"{self.tool_dir / 'mem-info'} {pid} -i {interval} { f'-l {limits}' if limits else ''}"
        logging.info(f'cmd: {cmd}')
        stdin, stdout, stderr = self.ssh.exec_command(f'{cmd}')
        
        results = []
        while (line := stdout.readline()):
            msg: Response = orjson.loads(line)
            code = msg['code']
            match code:
                case 0:
                    data: MemInfoData = msg['data']
                    logging.info(f'mem_proc: {data}')
                    results.append({
                        'timestamp': data['timestamp'],
                        **data['statm'],
                        **data['status'],
                        **data['meminfo']
                    })
                case 1:
                    logging.error(f'error: {msg["msg"]}')
                    break
                case 2:
                    logging.info(f'info: {msg["msg"]}')
                    break
                case _:
                    logging.error(f'unknown code: {code}')
                    break
        df = pl.DataFrame(results)
        return df
    
    def monitor_mem_cgrp(self) -> MemCgrpInfo:
        memory_usage_in_bytes = self.cgroup_dir / 'memory.usage_in_bytes'
        memory_kmem_usage_in_bytes = self.cgroup_dir / 'memory.kmem.usage_in_bytes'
        memory_memsw_usage_in_bytes = self.cgroup_dir / 'memory.memsw.usage_in_bytes'
        
        cmd = f'cat {memory_usage_in_bytes} {memory_kmem_usage_in_bytes} {memory_memsw_usage_in_bytes}'
        # logging.info(f'cmd: {cmd}')
        _, stdout, stderr = self.ssh.exec_command(f'{cmd}')
        # err = stderr.read().decode('utf-8')
        # err = err.strip()
        # if err:
        #     logging.error(f'error: {err}')
        memory_usage = int(stdout.readline().strip())
        memory_kmem_usage = int(stdout.readline().strip())
        memory_memsw_usage = int(stdout.readline().strip())
        cgrp : MemCgrpInfo =  {
            'memory_usage': memory_usage,
            'memory_kmem_usage': memory_kmem_usage,
            'memory_memsw_usage': memory_memsw_usage
        }
        return cgrp
        
    
    def test_model(self, mem_limit: int, model_path: str,
                   pp: int = 0, tg: int = 0, mmap: int = 1, moniter_mem: bool = True):
        cmd = f"{self.base_dir / 'run_llama.sh'} {mem_limit} {model_path} {pp} {tg} {mmap}"
        stdin, stdout, stderr = self.ssh.exec_command(f'{cmd}')
        pid = int(stdout.readline().strip())
        if moniter_mem:
            q1 = queue.Queue()
            def worker1():
                while True:
                    _, stdout, _ = self.ssh.exec_command('pgrep llama-bench')
                    pid = stdout.readline().strip()
                    if pid:
                        pid = int(pid)
                        break
                    else:
                        time.sleep(0.01)
                df = self.monitor_mem(pid=pid)
                q1.put(df)
            t1 = threading.Thread(target=worker1)
            # stdin.write('\n')
            # t1.start()
            
            q2 = queue.Queue()
            worker2_running = True
            def worker2():
                while worker2_running:
                    data = self.monitor_mem_cgrp()
                    timestamp = int(time.time())
                    data['timestamp'] = timestamp
                    logging.info(f'mem_cgrp: {data}')
                    q2.put(data)
                    time.sleep(0.3)
            t2 = threading.Thread(target=worker2)
            stdin.write('\n')
            t1.start()
            t2.start()
        else:
            stdin.write('\n')
        lantency = []
        while (line := stdout.readline()):
            data = orjson.loads(line)
            lantency.append(data)
        if moniter_mem:
            t1.join()
            worker2_running = False
            t2.join()
            
        lantency = pl.DataFrame(lantency)
        ret = {
            'lantency': lantency,
        }
        
        if moniter_mem:
            memory_proc = q1.get()
            ret['memory_proc'] = memory_proc
            
            memory_cgrp = []
            while not q2.empty():
                memory_cgrp.append(q2.get())
            memory_cgrp = pl.DataFrame(memory_cgrp)
            ret['memory_cgrp'] = memory_cgrp

        return ret
        
        

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    
    config: RemoteConfig = {
        'host': '192.168.124.3',
        'port': 22,
        'user': 'yang',
        'password': None,
        'base_dir': '/home/yang/project/mem-monitor',
        'tool_dir': 'tools',
        'cgroup_dir': '/sys/fs/cgroup/memory/test'
    }
    remote = Remote(config)
    # remote.demo_test()
    results = remote.test_model(mem_limit= 5 * 1024 ** 3,
                           model_path='/home/yang/model/DeepSeek-V2-Lite.Q4_K_M.gguf',
                           pp=512, mmap=1)
    for name, df in results.items():
        print(name)
        print(df)
        
    
    