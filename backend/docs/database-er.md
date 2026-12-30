# SwasthyaSetu entity relationships

[Schema, constraints and decisions](database-design.md) · Phase 1B

The diagram covers all 26 business tables plus the existing Django User. Read the label as the foreign key on the right-hand entity. Common facility ownership (F) and recording user (A) are inherited from the specification and omitted for readability. Audit and sync targets are logical references. Conditional uniqueness and status constraints appear in the schema.

```mermaid
erDiagram
    User ||--o{ StaffMembership : user
    User o|--o{ Patient : user
    ServiceArea o|--o{ Patient : service_area
    Patient ||--o{ ConsentRecord : patient
    ConsentRecord o|--o| ConsentRecord : previous_record
    Patient ||--o{ Encounter : patient
    StaffMembership o|--o{ Encounter : assisted_by
    Facility o|--o{ AuditLog : facility
    User o|--o{ AuditLog : actor_user
    StaffMembership o|--o{ AuditLog : actor_membership
    StaffMembership o|--o{ TriageRuleVersion : validated_by
    Encounter ||--o{ TriageAssessment : encounter
    TriageRuleVersion ||--o{ TriageAssessment : rule_version
    TriageAssessment o|--o{ TriageAssessment : parent_assessment
    ConsentRecord o|--o{ TriageAssessment : voice_consent
    ConsentRecord o|--o{ TriageAssessment : ai_consent
    TriageAssessment ||--o{ SymptomFinding : assessment
    TriageAssessment ||--o| AssessmentConfirmation : assessment
    TriageAssessment o|--o| AssessmentConfirmation : result_assessment
    TriageAssessment ||--o{ ClinicalOverride : assessment
    StaffMembership ||--o{ ClinicalOverride : doctor
    ClinicalOverride o|--o| ClinicalOverride : previous_override
    StaffMembership ||--o{ DoctorAvailability : doctor
    Encounter ||--o{ Consultation : encounter
    StaffMembership ||--o{ Consultation : doctor
    TriageAssessment o|--o{ Consultation : assessment
    Consultation o|--o| Consultation : supersedes
    Encounter ||--o{ QueueEntry : encounter
    TriageAssessment o|--o{ QueueEntry : assessment
    ClinicalOverride o|--o{ QueueEntry : override
    QueueCounter ||--o{ QueueEntry : counter
    StaffMembership o|--o{ QueueEntry : assigned_doctor
    Facility ||--o{ Referral : source_facility
    Facility ||--o{ Referral : destination_facility
    Encounter ||--o{ Referral : source_encounter
    Encounter o|--o{ Referral : destination_encounter
    TriageAssessment o|--o{ Referral : assessment
    Consultation o|--o{ Referral : consultation
    StaffMembership ||--o{ Referral : referred_by
    StaffMembership o|--o{ Referral : accepted_by
    ConsentRecord o|--o{ Referral : sharing_consent
    Encounter o|--o{ EmergencyAlert : encounter
    TriageAssessment o|--o{ EmergencyAlert : assessment
    Referral o|--o{ EmergencyAlert : referral
    StaffMembership o|--o{ EmergencyAlert : acknowledged_by
    StaffMembership o|--o{ EmergencyAlert : resolved_by
    Consultation ||--o{ FollowUp : consultation
    StaffMembership o|--o{ FollowUp : assigned_to
    Encounter o|--o{ FollowUp : completed_encounter
    StaffMembership ||--o{ ASHAAssignment : asha
    ServiceArea ||--o{ ASHAAssignment : service_area
    Medicine ||--o{ MedicineStock : medicine
    StaffMembership ||--o{ MedicineStock : verified_by
    Patient o|--o{ Complaint : patient
    Encounter o|--o{ Complaint : encounter
    StaffMembership o|--o{ Complaint : assigned_to
    Complaint ||--o{ ComplaintEvent : complaint
    StaffMembership o|--o{ ComplaintEvent : assigned_to
    User ||--o{ SyncDevice : user
    SyncDevice ||--o{ SyncOperation : device
    StaffMembership o|--o{ SyncOperation : reviewed_by
```
