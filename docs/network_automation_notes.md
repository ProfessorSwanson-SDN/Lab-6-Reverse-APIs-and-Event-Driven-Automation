
# Network Automation: Security and Compatibility Notes

## 1. NETCONF Compatibility Issue

During live NETCONF testing, ncclient 0.7.1 and
Paramiko 5.1.0 encountered a KeyError associated
with the legacy ssh-rsa algorithm identifier.

Source code inspection revealed that ncclient
used the trusted RSA host key identifier to
populate Paramiko's preferred host key algorithms.

Independent OpenSSH testing confirmed that the
Cisco IOS XE device supported modern RSA-SHA2
signature algorithms.

## 2. NETCONF Resolution

A targeted compatibility helper was implemented
in src/netconf_helper.py.

The helper translates the ssh-rsa preference into
rsa-sha2-512 and rsa-sha2-256 while retaining
strict SSH host key verification.

Live testing confirmed successful negotiation
using rsa-sha2-512.

The helper executes in an isolated subprocess
to prevent its temporary Paramiko modification
from affecting the FastAPI application's other
SSH operations.

No installed library source files were modified,
and no dependency downgrade was required.

## 3. RESTCONF Certificate Validation

The Cisco sandbox presented a self-signed TLS
certificate without a matching hostname.

The certificate was independently retrieved
through a trusted SSH session and compared
against the certificate presented by HTTPS.

The RESTCONF implementation requires certificate
validation and enforces SHA-256 certificate pinning.

The trusted certificate is stored locally at:

    ~/.certs/cisco-sandbox.pem

Standard hostname validation is disabled only
within this certificate-pinned RESTCONF client.

Production environments should use certificates
with valid hostnames and appropriate trust chains.

Certificate replacements must be independently
verified before updating the trusted local file.

## 4. Netmiko Security

Netmiko uses strict SSH host key verification
and the system known_hosts file.

Device credentials are supplied through
environment variables rather than hardcoded
into application source code.

## 5. Validation Results

Date: November 30, 2026

- Netmiko webhook: HTTP 200
- RESTCONF webhook: HTTP 200
- NETCONF webhook: HTTP 200
- NETCONF RSA-SHA2 negotiation: PASS
- NETCONF raw XML preservation: PASS
- RESTCONF raw JSON preservation: PASS
- Cross-protocol hostname consistency: PASS
- Sequential post-integration regression tests: PASS
- Installed dependency consistency: PASS
- Requirements dry-run validation: PASS

Live device hostname: PythonRouter

## 6. Maintenance Considerations

The NETCONF compatibility helper relies on a
private Paramiko attribute. Dependency upgrades
require compatibility and regression testing.

Validated dependency versions are explicitly
declared in requirements.txt.

Concurrent request stress testing, clean-environment
installation testing, and a comprehensive dependency
vulnerability audit remain outside the completed
validation scope.

The compatibility helper should be reassessed
when upstream library updates resolve the issue.

