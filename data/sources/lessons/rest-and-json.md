# Read-only REST and JSON

Original pilot lesson. Objective introduced: 200-301 v1.1, 6.5. Independent
technical review is pending.

## Explain

A REST-style HTTP interface identifies resources and uses HTTP methods with
defined semantics. GET requests a representation; it should not be designed
to change device configuration. JSON is one possible representation format,
not an authorization mechanism or a guarantee that an API follows REST.

Authentication identifies a caller. Authorization decides what that caller may
do. An agent's ability to discover an API does not grant permission to use it.

## Worked example

This is an invented training interface, not a Cisco product endpoint:

    GET /training/interfaces/ethernet1

    {"name": "ethernet1", "enabled": true, "mtu": 1500}

The name is a JSON string, enabled is a boolean, and mtu is a number.
A read-only learner role may inspect the representation but may not change
the interface. No request in this pilot reaches a real network device.

## Common mistake

HTTP success and valid JSON do not prove that the returned data is current,
authorized for the caller, or correct for the requested task.

## Practise

1. Is the JSON value "true" the same type as true? Answer: no; the first is a
   string and the second a boolean.
2. Should an agent turn a request to explain an interface into a configuration
   write? Answer: no; that is a different capability requiring explicit policy.

## Reference and scope

Objective source: https://learningnetwork.cisco.com/s/ccna-v1-1-exam-topics
HTTP background: https://www.rfc-editor.org/rfc/rfc9110
This sample does not implement a network controller or certify API competence.
