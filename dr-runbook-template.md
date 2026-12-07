# Disaster Recovery Runbook
## Kawa Coffee — Online Ordering System
### Document Reference: DR-2026-001

---

**Prepared by:** ___________________________
**Date:** ___________________________
**System covered:** Kawa Coffee Online Ordering (kawa-orders-db + web tier)
**Lab completed via:** Upepo Labs — Lab 10: The Disaster Recovery Wake-Up Call

---

## SECTION 1: What We're Protecting Against

**The incident that triggered this plan:**
_______________________________________________
_______________________________________________

**Business impact of the original 18-hour outage:**
_______________________________________________
_______________________________________________

**What we are NOT protecting against (explicitly out of scope):**
_______________________________________________

---

## SECTION 2: Recovery Objectives

Two numbers define every disaster recovery plan. Fill these in based on what
Kawa Coffee's business can actually tolerate — not the smallest number
technically possible.

**RTO (Recovery Time Objective)**
*How long can the ordering system be down before it seriously damages the business?*

Our target RTO: _______________________________________________

**RPO (Recovery Point Objective)**
*How much data can we afford to lose — measured in time, not records?
If the database fails at 2:00pm, how far back can our restored data be
from before the business is seriously damaged?*

Our target RPO: _______________________________________________

**Why these numbers and not smaller ones:**
_______________________________________________
_______________________________________________

---

## SECTION 3: Architecture Before This Lab

**Single points of failure identified:**
- [ ] Single Availability Zone for RDS
- [ ] Single EC2 instance / no load balancer
- [ ] No automated backups configured
- [ ] No cross-region replication
- [ ] Other: _______________________________________________

**SPOF Audit Trail — every gap, and where it was closed:**

| Single Point of Failure | Closed by (which lab / feature) |
|---|---|
| No audit trail of who changed what | Lab 5 — CloudTrail |
| Single EC2 instance, no redundancy | Lab 6 — ALB + Auto Scaling Group |
| No real-time monitoring or alerting | Lab 7 — CloudWatch dashboards + SNS |
| Single-region delivery, slow for distant users | Lab 8 — CloudFront |
| Manual, forgettable operational tasks | Lab 9 — Lambda + EventBridge |
| Single-AZ database, no tested recovery | Lab 10 — RDS Multi-AZ + this drill |

---

## SECTION 4: Architecture After This Lab

**RDS configuration:**
- Multi-AZ enabled: Yes / No
- Automated backup retention period: _______ days
- Backup window: _______________________________________________

**Compute configuration:**
- Number of Availability Zones: _______________________________________________
- Load balancer in place: Yes / No

**Backup verification:**
- Last successful snapshot tested: _______________________________________________
- Snapshot restore time observed during drill: _______________________________________________

---

## SECTION 5: Failover Procedure

Write the exact steps someone should follow if the primary database
becomes unavailable — written so a teammate unfamiliar with this system
could follow it under pressure.

1. _______________________________________________
2. _______________________________________________
3. _______________________________________________
4. _______________________________________________
5. _______________________________________________

---

## SECTION 5B: Communication Plan

Technical recovery is only half a disaster recovery plan. Write down who
tells customers what, and through which channel, while the system is down.

**Who is notified first (internal):** _______________________________________________
**In what order are other stakeholders informed:** _______________________________________________
**What do customers see / are told during the outage:** _______________________________________________
**Who has authority to declare "all clear":** _______________________________________________

---

## SECTION 6: The Game Day Drill — Part A: Infrastructure Failure

Complete this section after simulating the Multi-AZ failover.

**What we simulated:**
_______________________________________________

**Time failure was triggered:** _______________________________________________
**Time service was restored:** _______________________________________________
**Actual downtime:** _______________________________________________

**Did we meet our RTO target?** Yes / No

**What went differently than expected:**
_______________________________________________
_______________________________________________

---

## SECTION 6B: The Game Day Drill — Part B: Bad Data / Point-in-Time Recovery

Multi-AZ protects against infrastructure failure — it does NOT protect
against bad data, since a mistake replicates instantly to the standby too.
Complete this section after deliberately simulating a data mistake and
recovering using point-in-time recovery.

**What data mistake we simulated:**
_______________________________________________

**Time the bad change was made:** _______________________________________________
**Restore point selected (timestamp just before the mistake):** _______________________________________________
**Time recovery completed:** _______________________________________________

**How much data — measured in time — would have been lost in a real
scenario if this had been a genuine mistake discovered immediately?**
_______________________________________________

**Did we meet our RPO target?** Yes / No
**If not, what would need to change to meet it?**
_______________________________________________

---

## SECTION 7: Cost of Resilience

**Monthly cost before DR improvements:** _______________________________________________
**Monthly cost after DR improvements:** _______________________________________________
**Cost of the original 18-hour outage (lost sales estimate):** _______________________________________________

**Is the added monthly cost justified?**
_______________________________________________

**The cost of doing nothing:**
In Lab 4, Pamoja Foundation's single EC2 instance was a "single point of
failure" — one component whose failure meant total outage. Kawa Coffee's
single-AZ database was the exact same pattern, just a different service.
State in one sentence why "it hasn't failed yet" is not evidence that a
single point of failure is safe to leave unaddressed:
_______________________________________________

---

## SECTION 7B: Full-Series AWS Service Inventory

The capstone deliverable. List every AWS service used across all 10 labs
and, in your own words, the ONE specific problem each one solved. This
document is your interview-prep artifact — proof you can defend not just
that you used a service, but why.

| # | Service | Problem it solved (in your own words) |
|---|---|---|
| 1 | S3 | |
| 2 | IAM (policies) | |
| 3 | DynamoDB | |
| 4 | SNS | |
| 5 | EC2 | |
| 6 | IAM (roles) | |
| 7 | CloudTrail | |
| 8 | S3 Versioning / Object Lock | |
| 9 | IAM Access Analyzer | |
| 10 | Application Load Balancer | |
| 11 | Auto Scaling | |
| 12 | CloudWatch (alarms) | |
| 13 | CloudWatch Logs / Logs Insights | |
| 14 | CloudFront | |
| 15 | Lambda | |
| 16 | EventBridge | |
| 17 | RDS (Multi-AZ) | |

---

## SECTION 8: Lessons Learned

**What surprised you most during the drill:**
_______________________________________________
_______________________________________________

**What would you do differently if Kawa Coffee had 50 locations instead of 8:**
_______________________________________________
_______________________________________________

**The single most important thing you would implement first in any
new production database, based on everything across this 10-lab series:**
_______________________________________________
_______________________________________________

---

## SECTION 9: Sign-Off

**This runbook should be reviewed:** every _______ months, or after any
significant architecture change.

**Next scheduled review date:** _______________________________________________

---

*This runbook was completed as part of the Upepo Labs AWS Cloud Practitioner
hands-on lab series — the tenth and final lab. It represents a real, tested
disaster recovery plan built and verified in a live AWS Free Tier environment,
covering compute, storage, database, monitoring, and access control together.*

*This is your capstone portfolio piece. Publish it, or keep it as proof
you don't just know AWS services individually — you know how they work
together under pressure.*
