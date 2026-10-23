# VLANs and broadcast domains

Original pilot lesson. Objective introduced: 200-301 v1.1, 2.1. Independent
technical review is pending. The pilot does not configure real switches.

## Explain

A VLAN is a logical Layer 2 broadcast domain.

A Layer 2 broadcast in VLAN 10 is not ordinarily forwarded into VLAN 20 by
switching alone. Communication between different IP subnets on these VLANs
requires a routing function and permitted policy. A VLAN is not encryption
and does not replace access control.

## Worked example

Imagine one switch with four untagged data access ports:

    Accounting A -- [VLAN 10]       [VLAN 20] -- Training A
    Accounting B -- [VLAN 10]       [VLAN 20] -- Training B

An Accounting A ARP broadcast stays within VLAN 10's Layer 2 broadcast domain.
The drawing omits trunks and routing deliberately. A data access port ordinarily
belongs to one data VLAN; voice-VLAN configurations are a separate case.

An 802.1Q trunk can carry multiple permitted VLANs between switches. Native-VLAN
and allowed-VLAN settings matter; "trunk" does not mean every VLAN is always
forwarded or every frame is tagged.

## Common mistake

Two computers plugged into the same physical switch need not share a broadcast
domain. Conversely, one VLAN may span several switches over suitable links.

## Practise

1. Does placing two ports in different VLANs encrypt their traffic? Answer: no.
   VLAN membership separates Layer 2 forwarding domains; it is not cryptography.
2. Can two hosts in different IP subnets communicate through Layer 2 switching
   alone? Answer: no; their inter-subnet traffic needs a routing function.

## Reference and scope

Objective source: https://learningnetwork.cisco.com/s/ccna-v1-1-exam-topics
This introduces the concept. Configuration, verification, native VLANs, voice
VLANs, and inter-VLAN exercises still need separate reviewed modules.
