# IPv4 subnet boundaries

Original pilot lesson. Objective introduced: 200-301 v1.1, 1.6. This paper exercise
does not establish device-configuration proficiency or complete objective coverage.
Independent technical review is pending.

## Explain

An IPv4 address has 32 bits. A /26 prefix reserves 26 bits for the network and
leaves 6 host bits. Its mask is 255.255.255.192. The block contains 2^6 = 64
addresses. For an ordinary /26 broadcast subnet, 62 are usable host addresses:
the network and broadcast addresses are not assigned to hosts.

Do not apply the "subtract two" shortcut blindly to /31 point-to-point links or
/32 host routes; these have different uses.

## Worked example

For 192.0.2.70/26:

- Network: 192.0.2.64.
- First host: 192.0.2.65.
- Last host: 192.0.2.126.
- Broadcast: 192.0.2.127.
- Next /26 network: 192.0.2.128.

The final-octet blocks begin at 0, 64, 128, and 192. The address 70 lies in the
64-127 block. These addresses are documentation examples, not a deployment plan.

## Common mistake

Adding 64 to the host address does not find the next network. Find the block
boundary first. A prefix describes bits, not a fixed number of decimal octets.

## Practise

1. What network contains 192.0.2.130/26? Answer: 192.0.2.128/26, because 130 is
   within the 128-191 block.
2. Can 192.0.2.127 be an ordinary host in 192.0.2.64/26? Answer: no; it is that
   subnet's broadcast address.

Explain your result before checking it with Python's standard-library ipaddress
module. A calculator should verify arithmetic rather than invent an explanation.

## Reference and scope

Objective source: https://learningnetwork.cisco.com/s/ccna-v1-1-exam-topics
Addressing background: https://www.rfc-editor.org/rfc/rfc4632
This is an original explanation, not a reproduction of a certification lesson.
