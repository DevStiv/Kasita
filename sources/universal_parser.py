import re
from dataclasses import dataclass
from typing import Optional, List

@dataclass
class ParsedProxy:
    host: str
    port: int
    protocol: str
    username: Optional[str] = None
    password: Optional[str] = None
    raw: str = ""

    @property
    def formatted(self) -> str:
        if self.username and self.password:
            return f"{self.protocol}://{self.username}:{self.password}@{self.host}:{self.port}"
        return f"{self.protocol}://{self.host}:{self.port}"

def parse_proxies_universal(text: str, default_protocol: str = "http") -> List[ParsedProxy]:
    parsed_list: List[ParsedProxy] = []
    seen = set()
    
    pattern = re.compile(
        r'(?:(?P<protocol>(?i)http|https|socks4|socks5|socks5h)://)?' 
        r'(?:(?P<user1>[^:@/\s]+):(?P<pass1>[^:@/\s]+)@)?'           
        r'(?P<host>[a-zA-Z0-9.-]+(?:[a-zA-Z0-9-]{2,}))'               
        r':(?P<port>\d{1,5})'                                        
        r'(?::(?P<user2>[^:@/\s]+):(?P<pass2>[^:@/\s]+))?'            
    )

    lines = text.splitlines()
    for raw_line in lines:
        line = raw_line.strip()
        if not line: continue
            
        detected_protocol = default_protocol
        lower_line = line.lower()
        if "[socks5]" in lower_line or "socks5 " in lower_line or "socks5-" in lower_line: detected_protocol = "socks5"
        elif "[socks4]" in lower_line or "socks4 " in lower_line or "socks4-" in lower_line: detected_protocol = "socks4"
        elif "[https]" in lower_line or "https " in lower_line or "https-" in lower_line: detected_protocol = "https"
        elif "[http]" in lower_line or "http " in lower_line or "http-" in lower_line: detected_protocol = "http"

        for match in pattern.finditer(line):
            d = match.groupdict()
            host, port_str = d.get("host"), d.get("port")
            if not host or not port_str: continue
                
            try:
                port = int(port_str)
                if port <= 0 or port > 65535: continue
            except ValueError: continue
                
            protocol = (d.get("protocol") or detected_protocol).lower()
            if protocol == "socks5h": protocol = "socks5"
                
            username = d.get("user1") or d.get("user2")
            password = d.get("pass1") or d.get("pass2")
            
            signature = (protocol, host, port, username, password)
            if signature not in seen:
                seen.add(signature)
                parsed_list.append(ParsedProxy(host=host, port=port, protocol=protocol, username=username, password=password, raw=raw_line))

    return parsed_list
