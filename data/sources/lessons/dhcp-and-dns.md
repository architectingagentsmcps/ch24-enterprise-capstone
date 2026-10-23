# DHCP and DNS have different jobs

Original pilot lesson. Objective introduced: 200-301 v1.1, 4.3. Independent
technical review is pending.

## Explain

DHCP can supply a host with an address lease and other network settings.
DNS resolves names using records. DHCP does not replace DNS, and a DNS answer
does not itself configure the client's interface.

For an initial DHCPv4 lease exchange, a common sequence is Discover, Offer,
Request, Acknowledge. Renewals do not necessarily repeat that entire broadcast
sequence. DHCPv4 servers and clients use UDP ports 67 and 68 respectively.

Classic DNS uses port 53 over UDP or TCP. Do not teach "DNS only uses UDP."

## Worked example

A laptop joins an isolated training LAN. DHCP assigns 192.0.2.70/26, a default
gateway, and a DNS-server address. The learner then asks DNS for a training
server's address. These are separate exchanges: obtaining a lease and resolving
a name.

If addressing is correct but name resolution fails, investigate DNS settings and
responses rather than assuming that a new address lease fixes every problem.

## Common mistake

A successful DNS lookup does not prove that the requested application is
reachable. Routing, policy, and the application service still matter.

## Practise

1. Which service commonly provides the client's DNS-server address during
   initial configuration? Answer: DHCP may provide it as an option.
2. Does a static IP configuration make DNS unnecessary? Answer: no; the host
   can still need name resolution.

## Reference and scope

Objective source: https://learningnetwork.cisco.com/s/ccna-v1-1-exam-topics
Protocol background: https://www.rfc-editor.org/rfc/rfc2131
This is a conceptual fixture, not captured production traffic.
