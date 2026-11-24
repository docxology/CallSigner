"""Signature vectors for the signed-distribution proposal. Not part of the package.

The Ed25519 code here follows the arithmetic of RFC 8032 so that the proposal
can ship concrete accept and reject vectors without adding a dependency. It is
not constant-time and must not sign with a real key. A deployment would choose
a vetted implementation.
"""
