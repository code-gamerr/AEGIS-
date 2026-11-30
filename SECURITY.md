# Security Policy

## Supported Versions

AEGIS is currently in active development (v0.1.0). Security updates are applied to the main branch.

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | :white_check_mark: |

## Security Features

### Credential Management
- **No hardcoded passwords**: All user credentials must be set via environment variables
- Required variables: `AEGIS_ADMIN_PASSWORD`, `AEGIS_OPERATOR_PASSWORD`, `AEGIS_ANALYST_PASSWORD`
- Use strong, unique passwords in production
- Passwords are hashed using PBKDF2-HMAC-SHA256 with 120,000 iterations

### Archive Extraction
- Safe tarfile/zipfile extraction with path traversal prevention
- Validates all archive members before extraction
- Rejects absolute paths, parent directory references, and symlinks

### Audit Trail
- Immutable audit log for all mutations
- Every action is logged with actor, timestamp, resource, and purpose
- Retention policies are explicitly configured and enforced

### Access Control
- Role-based access control (admin, operator, analyst)
- High-impact actions (`isolate`, `restore`, `contain`) require operator or admin role
- Kill switch to freeze all autonomous actions

### Rate Limiting
- Login attempts are rate-limited (12 attempts per 10 minutes per username)

## Known Security Considerations

### Acceptable Warnings
The following security warnings from static analysis tools are **acceptable** and do not require remediation:

1. **B311 (bandit)**: Random module usage in simulation/ML training code
   - Context: Used for benign/attack event generation and RL exploration (epsilon-greedy)
   - Risk: These are not security-critical operations
   - Status: Accepted

2. **B104 (bandit)**: Binding to 0.0.0.0
   - Context: Required for Docker container networking
   - Risk: Mitigated by network policies in production
   - Status: Accepted for containerized deployments

3. **B310 (bandit)**: urllib.urlopen for NSL-KDD dataset
   - Context: Downloading public ML dataset from known GitHub URL
   - Risk: URL is hardcoded and points to trusted source
   - Status: Accepted (optional download, can run offline)

4. **B603/B607 (bandit)**: Subprocess calls to gsutil
   - Context: GCS artifact upload/download in training pipeline
   - Risk: Command arguments are constrained; gsutil is a trusted binary
   - Status: Accepted (optional feature, requires GCS authentication)

### Transitive Dependency Vulnerabilities
Run `pip-audit` regularly to check for vulnerabilities in dependencies. As of latest audit:
- **Core runtime dependencies upgraded** to patched versions:
  - fastapi 0.165.0, uvicorn 0.55.0, starlette 1.10.0, cryptography 50.0.2
- **System packages** (ansible, ansible-core, dnspython, httplib2) are present in development environments but:
  - Not in `requirements.txt` (not AEGIS dependencies)
  - Not imported or used by AEGIS runtime code
  - Cannot be removed (system-managed via apt/debian)
  - Do not affect production containers when built from requirements.txt
- Monitor and upgrade dependencies regularly with `pip install --upgrade -r requirements.txt`

## Reporting a Vulnerability

If you discover a security vulnerability in AEGIS, please report it responsibly:

1. **Do not** open a public GitHub issue
2. Email the security team at: [your-security-email@example.com]
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if available)

We will acknowledge receipt within 48 hours and provide a detailed response within 7 days.

## Security Checklist for Production Deployment

- [ ] Set strong, unique passwords for all user roles via environment variables
- [ ] Enable HTTPS/TLS for API endpoints (use a reverse proxy like nginx or traefik)
- [ ] Configure network policies to restrict access to API (firewall, security groups)
- [ ] Use PostgreSQL instead of SQLite for production (better concurrency and security)
- [ ] Enable audit log retention and monitoring
- [ ] Configure kill switch procedures and operator access control
- [ ] Regularly update dependencies (`pip install --upgrade -r requirements.txt`)
- [ ] Run security scans (`bandit`, `pip-audit`, `npm audit`) in CI/CD
- [ ] Monitor for unusual activity in audit logs
- [ ] Back up the database regularly
- [ ] Review and tune governance settings (autonomy, auto-isolate, retention)

## Security Best Practices

### For Operators
- Use strong, unique passwords
- Enable two-factor authentication (if implemented)
- Review audit logs regularly
- Use the kill switch when investigating incidents
- Do not share credentials
- Log out after each session

### For Administrators
- Rotate credentials regularly
- Review policy imports and training runs
- Monitor for unauthorized access attempts
- Keep dependencies up to date
- Review and approve high-impact actions
- Maintain separation of duties (admin vs operator roles)

### For Developers
- Do not commit secrets to version control
- Use `.env` files locally (never commit `.env` to git)
- Run security scans before each commit
- Review all third-party dependencies before adding
- Follow secure coding practices (input validation, parameterized queries)
- Keep the research brief accurate (no inflated claims)

## References

- [OWASP Top Ten](https://owasp.org/www-project-top-ten/)
- [CWE Top 25](https://cwe.mitre.org/top25/)
- [NIST Cybersecurity Framework](https://www.nist.gov/cyberframework)
