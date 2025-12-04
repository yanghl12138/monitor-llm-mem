from typing import Any, TypedDict


class RemoteConfig(TypedDict):
    host: str
    port: int
    user: str
    password: str | None
    base_dir: str
    tool_dir: str
    cgroup_dir: str

class Statm(TypedDict):
    size: int
    resident: int
    shared: int
    trs: int
    drs: int
    dt: int
class Status(TypedDict):
    vmpeak: int
    vmsize: int
    vmlck: int
    vmpin: int
    vmhwm: int
    vmrss: int  
    vmdata: int
    vmstk: int
    vmexe: int
    vmlib: int
    vmpte: int
    vmswap: int
class MemInfo(TypedDict):
    memtotal: int
    memfree: int
    memavailable: int
    buffers: int
    cached: int
    swapcached: int
    swaptotal: int
    swapfree: int
    maped: int

class MemCgrpInfo(TypedDict):
    memory_usage: int
    memory_kmem_usage: int
    memory_memsw_usage: int
    
class MemInfoData(TypedDict):
    timestamp: int
    statm: Statm
    status: Status
    
class Response(TypedDict):
    code: int
    msg: str
    data: Any