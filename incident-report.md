# Security Incident Report
## Pamoja Foundation — AWS Environment
### Incident Reference: INC-2026-001

---

**Report prepared by:** ___________________________
**Date of investigation:** ___________________________
**Lab completed via:** Upepo Labs — Lab 5: The Intern Who Deleted Production

---

## SECTION 1: Incident Summary

**What happened (in your own words):**
_______________________________________________
_______________________________________________
_______________________________________________

**Date and time of incident:**
_______________________________________________

**AWS service(s) affected:**
_______________________________________________

**Estimated business impact:**
_______________________________________________

---

## SECTION 2: CloudTrail Investigation Findings

Complete this section after Block 2 of the lab.

**Event name (what API call was made):**
_______________________________________________

**Who made the call (IAM user or role):**
_______________________________________________

**When exactly (timestamp from CloudTrail):**
_______________________________________________

**From where (source IP address):**
_______________________________________________

**What resource was affected (bucket name / ARN):**
_______________________________________________

**Was CloudTrail enabled before the incident? (yes/no):**
_______________________________________________

**How long after the incident was it detected?**
_______________________________________________

---

## SECTION 3: Root Cause Analysis

Complete this section after Block 3 of the lab.

**Why did this happen? (technical cause):**
_______________________________________________
_______________________________________________

**Why did this happen? (process/human cause):**
_______________________________________________
_______________________________________________

**What permissions did the user have that they should NOT have had?**
_______________________________________________
_______________________________________________

**What was missing that would have prevented this?**
- [ ] Least privilege IAM policy
- [ ] MFA requirement on sensitive actions
- [ ] S3 versioning enabled
- [ ] S3 Object Lock enabled
- [ ] CloudTrail enabled BEFORE the incident
- [ ] Separation of dev and admin access
- [ ] Other: _______________________________________________

---

## SECTION 4: Remediation Steps Taken

Complete this section after Blocks 3–5 of the lab.

**IAM changes made:**
_______________________________________________
_______________________________________________

**S3 protections added:**
_______________________________________________
_______________________________________________

**Monitoring/alerting added:**
_______________________________________________
_______________________________________________

---

## SECTION 5: Recommendations to Leadership

Write 3–5 bullet points you would present to Pamoja Foundation's board.
Use plain language — no AWS jargon.

•  _______________________________________________
   _______________________________________________

•  _______________________________________________
   _______________________________________________

•  _______________________________________________
   _______________________________________________

•  _______________________________________________
   _______________________________________________

•  _______________________________________________
   _______________________________________________

---

## SECTION 6: What Would Have Happened Without CloudTrail?

In 2–3 sentences, explain what the investigation would have looked like
if CloudTrail had NOT been enabled before the incident.

_______________________________________________
_______________________________________________
_______________________________________________

---

## SECTION 7: Lessons Learned

**One thing that surprised you during this lab:**
_______________________________________________
_______________________________________________

**The single most important thing you would implement first
in any new AWS environment, based on what you learned today:**
_______________________________________________
_______________________________________________

**One question this lab raised that you want to explore further:**
_______________________________________________
_______________________________________________

---

*This report was completed as part of the Upepo Labs AWS Cloud Practitioner
hands-on lab series. It represents real investigative and remediation work
performed in a live AWS Free Tier environment.*

*Publish this on LinkedIn or keep it as a portfolio piece —
it demonstrates incident response thinking, not just lab completion.*
