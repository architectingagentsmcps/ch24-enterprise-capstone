# Longest prefix match

Original pilot lesson. Objective introduced: 200-301 v1.1, 3.2. Independent
technical review is pending.

## Explain

For ordinary destination-based IP forwarding, the router selects the matching
installed route with the longest prefix. A larger prefix length is a more
specific destination match.

Administrative distance helps select between sources for the same destination
prefix when installing routes. A protocol's metric distinguishes its candidate
paths. Neither means "always forward using the globally lowest number."

## Worked example

Assume the following routes are installed and their next hops are reachable:

    Prefix         Next hop label
    0.0.0.0/0      R1
    10.0.0.0/8     R2
    10.1.0.0/16    R3

A packet for 10.1.2.3 matches all three prefixes. The /16 route is the longest
match, so this example forwards toward R3. A packet for 10.9.2.3 matches the
/8 and /0 routes and uses R2. A packet for 192.0.2.20 uses the default route R1.

## Common mistake

Do not compare administrative distance across differently sized matching
prefixes to override longest prefix match. First distinguish route installation
from packet forwarding.

## Practise

1. Add an installed 10.1.2.0/24 route toward R4. Which route matches 10.1.2.3 most
   specifically? Answer: /24 toward R4.
2. Remove the default route. Is 192.0.2.20 reachable using only the two remaining
   example routes? Answer: no matching route exists in this simplified table.

## Reference and scope

Objective source: https://learningnetwork.cisco.com/s/ccna-v1-1-exam-topics
This fixture excludes policy routing, recursive-resolution faults, and equal-cost
path details. It is not a complete routing implementation.
