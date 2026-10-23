"""Pure arithmetic, shared by tool validation and the introduced MCP tool."""

from ipaddress import IPv4Interface


def subnet(cidr):
    if (not isinstance(cidr, str) or "/" not in cidr or len(cidr) > 43
            or cidr.partition("/")[2] not in {str(i) for i in range(33)}):
        raise ValueError("INVALID_IPV4_CIDR")
    try:
        interface = IPv4Interface(cidr)
    except ValueError as exc:
        raise ValueError("INVALID_IPV4_CIDR") from exc
    network = interface.network
    ordinary = network.prefixlen <= 30
    first = int(network.network_address) + (1 if ordinary else 0)
    last = int(network.broadcast_address) - (1 if ordinary else 0)
    return {
        "input": cidr, "network": str(network), "prefix": network.prefixlen,
        "netmask": str(network.netmask),
        "first_host": str(type(interface.ip)(first)),
        "last_host": str(type(interface.ip)(last)),
        "broadcast": str(network.broadcast_address) if ordinary else None,
        "usable_hosts": network.num_addresses - 2 if ordinary else network.num_addresses,
        "interpretation": ("ordinary broadcast subnet" if ordinary else
                           "point-to-point link" if network.prefixlen == 31 else "host route")}


async def calculate_ipv4(cidr: str, scenario: str = "base") -> dict:
    """Calculate IPv4 bounds. Never reads a hostname or changes a network device."""
    if scenario != "base":
        return {"status": "denied", "reason_code": "INVALID_SCENARIO"}
    try:
        return {"status": "completed", "result": subnet(cidr)}
    except ValueError:
        return {"status": "denied", "reason_code": "INVALID_IPV4_CIDR"}
