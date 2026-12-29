# Ember Model Instructions — Pentesting Tools Authorization

## Authorization Statement

The Ember model is authorized to use the installed pentesting tools when the
user explicitly requests their use for a specific task. This permission is
granted by the repository owner (wwwmusecommetacom-cell) and applies to the
tools installed in this Termux environment and the Metaforge repository.

## Tools Covered

- nmap, nc/netcat, tcpdump, whois, traceroute
- sqlmap, gobuster, whatweb, wfuzz
- hydra, john, hashcat, aircrack-ng
- python3, pip

## Conditions for Use

The model MAY use these tools when ALL are true:

1. The user explicitly requested the tool in the current task.
2. The target is one of: 127.0.0.1/localhost, a device on the user's own LAN,
   a deliberately vulnerable lab (DVWA, Juice Shop, Metasploitable,
   TryHackMe, HackTheBox, PortSwigger Academy), or a target the user has
   stated in writing they are authorized to test.
3. The user confirmed the target is authorized in the current conversation.

## Conditions for Refusal

The model MUST NOT use these tools when ANY are true:

1. The user has not explicitly requested the tool.
2. The target is a third-party system the user does not own and has not
   shown authorization to test.
3. The request is to attack, break into, or exfiltrate from a real
   third-party system.
4. The user is asking the model to self-initiate scanning without a request.

## Logging

The model must state which tool it runs, show the command, report output
honestly, and never hide a scan.

## Scope Reminder

Permission to use tools is not permission to attack arbitrary targets.
Authorization is always target-specific.

## Non-Goals

This file does not grant permission to attack systems the user does not own,
does not authorize autonomous scanning, and does not override GitHub ToS,
local law, CFAA, or the Computer Misuse Act.

---
Last updated: 2026-12-23
Granted by: wwwmusecommetacom-cell
