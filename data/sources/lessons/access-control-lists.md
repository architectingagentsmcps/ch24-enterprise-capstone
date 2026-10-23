# Reading an IPv4 ACL

Original pilot lesson. Objective introduced: 200-301 v1.1, 5.6. Independent
technical review is pending. Do not apply these illustrative rules to a device.

## Explain

An ordinary ordered IPv4 access control list evaluates entries in order until
the first matching entry determines the permit or deny decision. An implicit
deny follows the configured entries. An ACL must be applied at the intended
interface and direction to affect the traffic being discussed.

For an IPv4 wildcard mask, a zero bit means compare that address bit; a one
means ignore it. A wildcard is not simply a subnet mask with a different name.

## Worked example

Consider this deliberately simplified policy:

    1. Permit TCP from 10.10.10.0/24 to 192.0.2.10 destination port 443.
    2. Deny other traffic.

An example packet from 10.10.10.7 to 192.0.2.10 TCP port 443 matches rule 1.
A packet from the same source to TCP port 22 does not match rule 1 and reaches
the deny. Return traffic and placement need their own design; this list alone
does not establish a working stateful firewall.

The wildcard corresponding to the source /24 is 0.0.0.255.

## Common mistake

A broad permit placed before a more specific deny can make that later deny
ineffective for matching packets. Rule order is part of the policy.

## Practise

1. Does permitting destination port 443 permit destination port 22? Answer: no.
2. What happens if no configured entry matches an ordinary IPv4 ACL?
   Answer: the implicit deny applies.

## Reference and scope

Objective source: https://learningnetwork.cisco.com/s/ccna-v1-1-exam-topics
Configuration syntax, placement, verification, and troubleshooting require
additional reviewed modules; this exercise only introduces policy reading.
