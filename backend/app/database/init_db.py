"""Database initialization and repeatable development seed script for SmartQMS.

Usage:
    python -m app.database.init_db          # Ensure schema and seed core records
    python -m app.database.init_db --reset  # Drop all tables and re-create schema (DEV ONLY)
"""

import sys
import os
import json
import argparse
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from app.database.connection import engine, SessionLocal, Base
from app.core.security import get_password_hash, verify_password
from app.models.user import User
from app.models.project import Project
from app.models.quality_plan import QualityObjective, QualityMetric, RiskAssessment, QualityAssurancePlan, ProjectMilestone
from app.models.requirement import Requirement, RequirementVersion, RequirementHistory
from app.models.review import Review, ReviewChecklistItem, ReviewFinding, GovernanceChecklist
from app.models.rdm import StageCDocument, ImpactEstimation, RDMWorkflow
from app.models.task import DevTask
from app.models.test_case import TestCase, TestExecution
from app.models.defect import Defect, DefectHistory
from app.models.release import Release, ReleaseGateResult
from app.models.capa import CAPA
from app.models.non_conformance import NonConformance
from app.models.audit import AuditLog
from app.models.document import DocumentRecord, DocumentVersion
from app.core.id_generation import generate_qms_id, is_canonical_qms_id
from app.routers.reviews import DEFAULT_DESIGN_CHECKLIST, DEFAULT_CODE_CHECKLIST, DEFAULT_REQUIREMENT_CHECKLIST

def utc_now():
    return datetime.now(timezone.utc)

def seed_users(db: Session):
    """Seed core development accounts and all 6 UAT personas idempotently."""
    default_users = [
        {
            "username": "admin",
            "email": os.getenv("SEED_ADMIN_EMAIL", "admin@smartqms.io"),
            "full_name": "Alex Mercer (System Administrator)",
            "role": "Administrator",
            "password": os.getenv("SEED_ADMIN_PASSWORD", "Admin@12345")
        },
        {
            "username": "qamanager",
            "email": os.getenv("SEED_QM_EMAIL", "qamanager@smartqms.io"),
            "full_name": "Sarah Jenkins (Quality Manager)",
            "role": "Quality Manager",
            "password": os.getenv("SEED_QM_PASSWORD", "Manager@12345")
        },
        {
            "username": "developer",
            "email": os.getenv("SEED_DEV_EMAIL", "developer@smartqms.io"),
            "full_name": "Liam Patel (Senior Backend Developer)",
            "role": "Developer",
            "password": os.getenv("SEED_DEV_PASSWORD", "Dev@12345")
        },
        {
            "username": "tester",
            "email": os.getenv("SEED_TESTER_EMAIL", "tester@smartqms.io"),
            "full_name": "Elena Rostova (Senior QA Engineer)",
            "role": "Tester",
            "password": os.getenv("SEED_TESTER_PASSWORD", "Tester@12345")
        },
        {
            "username": "reviewer",
            "email": os.getenv("SEED_REVIEWER_EMAIL", "reviewer@smartqms.io"),
            "full_name": "Marcus Vance (Principal Technical Reviewer)",
            "role": "Reviewer",
            "password": os.getenv("SEED_REVIEWER_PASSWORD", "Reviewer@12345")
        },
        # Dedicated Persona UAT Accounts (Section 10)
        {
            "username": "ceo",
            "email": os.getenv("SEED_CEO_EMAIL", "ceo@smartqms.io"),
            "full_name": "Franklin Moore (Chief Executive Officer)",
            "role": "CEO",
            "password": os.getenv("SEED_CEO_PASSWORD", "Ceo@12345")
        },
        {
            "username": "lead_ba",
            "email": os.getenv("SEED_LEAD_BA_EMAIL", "lead_ba@smartqms.io"),
            "full_name": "Alice Chen (Lead Business Analyst)",
            "role": "BA Team",
            "password": os.getenv("SEED_LEAD_BA_PASSWORD", "Ba@12345")
        },
        {
            "username": "architect",
            "email": os.getenv("SEED_ARCHITECT_EMAIL", "architect@smartqms.io"),
            "full_name": "Carlos Mendez (Technical Architect)",
            "role": "Technical Architect",
            "password": os.getenv("SEED_ARCHITECT_PASSWORD", "Arch@12345")
        },
        {
            "username": "qa_lead",
            "email": os.getenv("SEED_QA_LEAD_EMAIL", "qa_lead@smartqms.io"),
            "full_name": "David Kim (Senior QA Lead)",
            "role": "QA Lead",
            "password": os.getenv("SEED_QA_LEAD_PASSWORD", "Qa@12345")
        }
    ]

    created = 0
    for u in default_users:
        existing = db.query(User).filter(
            (User.email == u["email"]) | (User.username == u["username"])
        ).first()
        if not existing:
            new_user = User(
                username=u["username"],
                email=u["email"],
                full_name=u["full_name"],
                password_hash=get_password_hash(u["password"]),
                role=u["role"],
                is_active=True,
                created_at=utc_now(),
                updated_at=utc_now()
            )
            db.add(new_user)
            created += 1
        else:
            # Ensure demo account is active and credential hash is aligned with seed password
            updated = False
            if not existing.is_active:
                existing.is_active = True
                updated = True
            if not verify_password(u["password"], existing.password_hash):
                existing.password_hash = get_password_hash(u["password"])
                updated = True
            if updated:
                db.commit()
    
    if created > 0:
        db.commit()
        print(f"  [+] Seeded {created} user accounts.")
    else:
        print("  [*] Core user accounts already exist.")

def seed_admin_only(db: Session):
    """Seed only the initial primary administrator account for clean production workspaces."""
    admin_email = os.getenv("INITIAL_ADMIN_EMAIL", "admin@smartqms.io")
    admin_user = os.getenv("INITIAL_ADMIN_USERNAME", "admin")
    admin_pass = os.getenv("INITIAL_ADMIN_PASSWORD", "Admin@12345")
    
    existing = db.query(User).filter(
        (User.email == admin_email) | (User.username == admin_user)
    ).first()
    if not existing:
        new_admin = User(
            username=admin_user,
            email=admin_email,
            full_name=os.getenv("INITIAL_ADMIN_NAME", "System Administrator"),
            password_hash=get_password_hash(admin_pass),
            role="Administrator",
            is_active=True,
            created_at=utc_now(),
            updated_at=utc_now()
        )
        db.add(new_admin)
        db.commit()
        print(f"  [+] Clean Administrator created: {admin_user} ({admin_email})")
    else:
        print(f"  [*] Administrator account already exists: {existing.username}")

def seed_phase3_ecommerce_data(db: Session):
    """Seed comprehensive e-commerce demonstration data for Phase 3."""
    admin_user = db.query(User).filter(User.username == "admin").first()
    qm_user = db.query(User).filter(User.username == "qamanager").first() or admin_user
    dev_user = db.query(User).filter(User.username == "developer").first() or admin_user
    reviewer_user = db.query(User).filter(User.username == "reviewer").first() or admin_user
    
    owner_id = admin_user.id if admin_user else 1
    qm_id = qm_user.id if qm_user else 1
    dev_id = dev_user.id if dev_user else 1
    reviewer_id = reviewer_user.id if reviewer_user else 1

    # 1. Project
    sample_project = db.query(Project).filter(Project.project_code == "ECOMM-CORE").first()
    if not sample_project:
        sample_project = Project(
            project_code="ECOMM-CORE",
            name="E-Commerce Core Platform",
            description="Mission-critical e-commerce platform handling catalog, shopping cart, checkout, payment webhooks, and inventory management.",
            status="active",
            project_owner_id=owner_id,
            created_at=utc_now(),
            updated_at=utc_now()
        )
        db.add(sample_project)
        db.commit()
        db.refresh(sample_project)
        print(f"  [+] Seeded project: {sample_project.project_code}")
    else:
        print(f"  [*] Project {sample_project.project_code} already exists.")

    # 2. Quality Objectives (Measurable objectives tied to organization problems)
    objectives_data = [
        {
            "title": "Zero Open Critical/High Transaction Defects at Release",
            "description": "Guarantee 100% idempotent webhook ingestion, zero double debit charges, and zero open critical/high transaction defects at release gate.",
            "quality_factor": "reliability",
            "target_value": 0.0,
            "measurement_unit": "defects",
            "priority": "critical",
            "status": "achieved",
            "measure": "Count of open Critical and High severity defects in payment, checkout, or cart transactions at release gate evaluation",
            "data_source": "Defects database, automated payment idempotency test logs, and release gate audit trail",
            "responsible_owner": "Elena Rostova (Senior Test Manager)",
            "problem_addressed": "Failed or duplicate transactions",
            "due_date": utc_now() + timedelta(days=60)
        },
        {
            "title": "100% Match Between Displayed Product Data and Master Catalogue",
            "description": "Enforce server-side re-computation of product line-item amounts and catalog reconciliation to eliminate pricing tampering and mismatched specifications.",
            "quality_factor": "correctness",
            "target_value": 100.0,
            "measurement_unit": "%",
            "priority": "high",
            "status": "in_progress",
            "measure": "Percentage of product attributes (title, SKU, price, stock, currency) verified identical between frontend store and master catalog database",
            "data_source": "Automated catalog reconciliation ETL jobs, pricing engine checksum audits, and product variant integrity logs",
            "responsible_owner": "Marcus Vance (Principal Technical Architect)",
            "problem_addressed": "Incorrect product information",
            "due_date": utc_now() + timedelta(days=45)
        },
        {
            "title": "100% of Requirements Reviewed and Baselined Before Design Sign-Off",
            "description": "Ensure zero design rework by requiring all requirements to pass formal elicitation inspection, conflict resolution, and SRS baselining before design freeze.",
            "quality_factor": "correctness",
            "target_value": 100.0,
            "measurement_unit": "%",
            "priority": "critical",
            "status": "achieved",
            "measure": "Ratio of functional requirements with approved reviews, stakeholder sign-offs, and locked SRS baseline prior to design baselining",
            "data_source": "RDM SRS Baseline ledger, requirement versions table, and BA verification sign-offs",
            "responsible_owner": "Priya Sharma (Lead Business Analyst)",
            "problem_addressed": "Inconsistent requirements",
            "due_date": utc_now() + timedelta(days=30)
        },
        {
            "title": "Defect Removal Efficiency of at Least 90% Prior to UAT",
            "description": "Catch bugs early in SDLC through rigorous unit, component, and integration tests to prevent late defect discovery in UAT or production leakage.",
            "quality_factor": "testability",
            "target_value": 90.0,
            "measurement_unit": "%",
            "priority": "high",
            "status": "in_progress",
            "measure": "Defect Removal Efficiency (DRE) = [Defects detected during Unit/Integration/System Testing] / [Total Pre-Release Defects] × 100",
            "data_source": "Defect detection phase telemetry, automated test suite reports, and UAT defect tracking history",
            "responsible_owner": "Quinn Adams (QA Lead)",
            "problem_addressed": "Defects found late in testing",
            "due_date": utc_now() + timedelta(days=45)
        },
        {
            "title": "100% of Required Governance Reviews Recorded Before Release",
            "description": "Guarantee complete review compliance with non-self approval, checklist completion, and tamper-proof ledger head quoting before release authorization.",
            "quality_factor": "integrity",
            "target_value": 100.0,
            "measurement_unit": "%",
            "priority": "critical",
            "status": "achieved",
            "measure": "Percentage of mandatory design, code, security, and release gate review checklists completed with non-self approvals recorded in the immutable audit ledger",
            "data_source": "Reviews table, ReviewChecklistItem signatures, and Evidence Ledger cryptographic head hash",
            "responsible_owner": "Sarah Jenkins (Project Manager)",
            "problem_addressed": "Untracked reviews before release",
            "due_date": utc_now() + timedelta(days=30)
        }
    ]

    obj_map = {}
    for obj_data in objectives_data:
        existing_obj = db.query(QualityObjective).filter(
            QualityObjective.project_id == sample_project.id,
            QualityObjective.title == obj_data["title"]
        ).first()
        if not existing_obj:
            existing_obj = QualityObjective(
                project_id=sample_project.id,
                title=obj_data["title"],
                description=obj_data["description"],
                quality_factor=obj_data["quality_factor"],
                target_value=obj_data["target_value"],
                measurement_unit=obj_data["measurement_unit"],
                priority=obj_data["priority"],
                owner_id=qm_id,
                status=obj_data["status"],
                measure=obj_data.get("measure"),
                data_source=obj_data.get("data_source"),
                problem_addressed=obj_data.get("problem_addressed"),
                responsible_owner=obj_data.get("responsible_owner"),
                due_date=obj_data["due_date"]
            )
            db.add(existing_obj)
            db.flush()
        else:
            # Enrich existing objective record if fields are missing
            if not existing_obj.measure:
                existing_obj.measure = obj_data.get("measure")
            if not existing_obj.data_source:
                existing_obj.data_source = obj_data.get("data_source")
            if not existing_obj.problem_addressed:
                existing_obj.problem_addressed = obj_data.get("problem_addressed")
            if not existing_obj.responsible_owner:
                existing_obj.responsible_owner = obj_data.get("responsible_owner")
        obj_map[obj_data["quality_factor"]] = existing_obj
    db.commit()

    # 3. Quality Risks & Mitigations
    risks_data = [
        {
            "risk_item": "Concurrent Payment Webhook Ingestion Race Condition",
            "category": "payment",
            "probability": "high",
            "impact": "high",
            "risk_score": 20,
            "mitigation_strategy": "Implement Redis distributed lock with unique idempotency token and 30-second TTL.",
            "status": "mitigated"
        },
        {
            "risk_item": "Client-Side Cart Price Tampering",
            "category": "data_integrity",
            "probability": "medium",
            "impact": "high",
            "risk_score": 15,
            "mitigation_strategy": "Mandatory server-side pricing engine re-evaluates all discount coupons and catalog prices on checkout.",
            "status": "mitigated"
        },
        {
            "risk_item": "Flash Sale Inventory Overselling",
            "category": "performance",
            "probability": "high",
            "impact": "medium",
            "risk_score": 12,
            "mitigation_strategy": "Use atomic database row locking (SELECT ... FOR UPDATE) inside order reservation transaction.",
            "status": "mitigating"
        }
    ]
    for r in risks_data:
        existing_r = db.query(RiskAssessment).filter(
            RiskAssessment.project_id == sample_project.id,
            RiskAssessment.risk_item == r["risk_item"]
        ).first()
        if not existing_r:
            new_r = RiskAssessment(
                project_id=sample_project.id,
                risk_item=r["risk_item"],
                category=r["category"],
                probability=r["probability"],
                impact=r["impact"],
                risk_score=r["risk_score"],
                mitigation_strategy=r["mitigation_strategy"],
                status=r["status"]
            )
            db.add(new_r)
    db.commit()

    # 3.1 Versioned Quality Assurance Plan (QAP v1.0, approved by Project Manager)
    qa_plan = db.query(QualityAssurancePlan).filter(
        QualityAssurancePlan.project_id == sample_project.id,
        QualityAssurancePlan.title == "E-Commerce Core Platform Quality Assurance Plan (QAP)"
    ).first()
    if not qa_plan:
        from app.core.quality_factors import calculate_factor_weights
        factors_data = calculate_factor_weights()
        pm_user = db.query(User).filter(User.username == "reviewer_user").first() or admin_user

        qa_plan = QualityAssurancePlan(
            project_id=sample_project.id,
            qms_id="AMS-ECOM-PLN-0001",
            version="1.0",
            title="E-Commerce Core Platform Quality Assurance Plan (QAP)",
            scope="Comprehensive quality management and governance for the ShopAssure E-Commerce Core Platform spanning Product Catalog, Shopping Cart Engine, Checkout Processing, Payment Webhooks (Stripe/Adyen), Inventory Synchronization, and Courier Logistics Tracking.",
            quality_standards="Uses concepts from ISO 9001:2015, ISO/IEC/IEEE 12207, IEEE 730, IEEE 829, ISO/IEC 25010, and CMMI-DEV v2.0 (not formally assessed).",
            review_cadence="Bi-weekly sprint peer code reviews, milestone architectural baselines, weekly defect triage, and mandatory pre-release gate reviews.",
            release_criteria_summary="Zero open Critical/High transaction defects; 100% mandatory checklist items passed; SRS baselined; Defect Removal Efficiency >= 90%; all reviews cryptographically recorded in Evidence Ledger.",
            status="approved",
            approved_by_id=pm_user.id,
            approved_by_name="Sarah Jenkins (Project Manager)",
            approved_at=utc_now() - timedelta(days=15),
            objectives_summary=json.dumps([
                "Zero Open Critical/High Transaction Defects at Release (Target: 0 defects)",
                "100% Match Between Displayed Product Data and Master Catalogue (Target: 100%)",
                "100% of Requirements Reviewed and Baselined Before Design Sign-Off (Target: 100%)",
                "Defect Removal Efficiency of at Least 90% Prior to UAT (Target: ≥90%)",
                "100% of Required Governance Reviews Recorded Before Release (Target: 100%)"
            ]),
            selected_factors=json.dumps(factors_data["factors"]),
            planned_reviews_tests=json.dumps([
                {"stage": "PLAN", "review": "Quality Assurance Plan Review & Factor Calibration", "test": "QMS System Diagnostics (Doctor)", "owner": "Sarah Jenkins (Project Manager)"},
                {"stage": "DEFINE", "review": "Requirements Elicitation Inspection & Conflict Resolution Sign-off", "test": "Acceptance Criteria Verification", "owner": "Priya Sharma (Lead Business Analyst)"},
                {"stage": "DESIGN", "review": "Architecture Design Review (DR-01-001/002) & Distributed Mutex Verification", "test": "Concurrency Simulation Harness", "owner": "Marcus Vance (Principal Technical Architect)"},
                {"stage": "CODE", "review": "Two-Person Peer Code Review (Strict Segregation of Duties)", "test": "Static Analysis (SAST) & Unit Tests (>85% coverage)", "owner": "Alex Rivera (Developer / QA)"},
                {"stage": "VERIFY", "review": "Defect Triage & Verification Retest Review", "test": "Integration Tests, Idempotency Simulation, DRE Gate", "owner": "Elena Rostova (Senior Test Manager)"},
                {"stage": "RELEASE", "review": "Release Gate Audit & Evidence Ledger Hash Verification", "test": "Automated Release Gate Suite & Release Passport Issuance", "owner": "Sarah Jenkins (Project Manager)"}
            ]),
            metrics_and_targets=json.dumps([
                {"metric": "Defect Removal Efficiency (DRE)", "target": "≥ 90.0%", "frequency": "Pre-UAT Milestone"},
                {"metric": "Development Productivity (DevP)", "target": "≥ 85.0%", "frequency": "Sprint Milestone"},
                {"metric": "Code Review Efficiency (CRe)", "target": "≥ 80.0%", "frequency": "Weekly"},
                {"metric": "Documentation Review Efficiency (DocRe)", "target": "≥ 85.0%", "frequency": "Milestone Baseline"},
                {"metric": "Open Critical / High Transaction Defects", "target": "0 defects", "frequency": "Continuous / Gate"},
                {"metric": "Test Suite Pass Rate", "target": "100.0%", "frequency": "Continuous Integration"}
            ]),
            release_gate_criteria=json.dumps([
                {"code": "RG-REQ", "description": "100% of functional requirements approved and baselined"},
                {"code": "RG-DES", "description": "Architecture design reviews passed and baselined with mutex specification"},
                {"code": "RG-CODE", "description": "100% of dev tasks peer code-reviewed without self-approval"},
                {"code": "RG-TEST", "description": "0 failing mandatory test executions in test suite"},
                {"code": "RG-DEF", "description": "0 open Critical or High severity defects across all modules"},
                {"code": "RG-AUD", "description": "Cryptographic Evidence Ledger verified intact from genesis"}
            ]),
            owners="Project Manager: Sarah Jenkins; Quality Manager: Alex Rivera; Technical Architect: Marcus Vance; Test Manager: Elena Rostova; Lead BA: Priya Sharma",
            revision_notes="Initial baseline release approved by Project Manager.",
            created_at=utc_now() - timedelta(days=20),
            updated_at=utc_now() - timedelta(days=15)
        )
        db.add(qa_plan)
        db.commit()

    # Backfill any legacy QA plan missing approval or QMS ID
    all_plans = db.query(QualityAssurancePlan).all()
    for p in all_plans:
        if not p.qms_id:
            p.qms_id = generate_qms_id(db, "ECOM", "PLN")
        if not p.approved_by_name:
            p.approved_by_name = "Sarah Jenkins (Project Manager)"
            p.approved_at = utc_now() - timedelta(days=15)
        if not p.status:
            p.status = "approved"
    db.commit()

    # 4. Requirements
    # A. Approved requirement with version history (REQ-01-001)
    req1 = db.query(Requirement).filter(Requirement.requirement_code == "REQ-01-001").first()
    if not req1:
        req1 = Requirement(
            requirement_code="REQ-01-001",
            project_id=sample_project.id,
            title="Payment Idempotency & Duplicate Webhook Prevention",
            description="The checkout webhook processor must accept unique X-Idempotency-Key headers and reject duplicate payment triggers within a 24-hour transaction window.",
            acceptance_criteria="1. Webhook endpoint must accept unique X-Idempotency-Key.\n2. Concurrent requests with same key must acquire atomic distributed lock.\n3. Duplicate callbacks return HTTP 200 with cached response.\n4. Zero double debit under 50 concurrent threads.",
            category="payment",
            priority="critical",
            risk_level="high",
            quality_factor="reliability",
            quality_objective_id=obj_map.get("reliability", None).id if obj_map.get("reliability") else None,
            is_mandatory=True,
            current_version=2,
            created_by=dev_id,
            assigned_to=reviewer_id,
            approval_status="approved",
            review_status="passed",
            review_comments="Formally verified and approved by Quality Director. Full idempotency contract meets ISO 25010 reliability standards.",
            created_at=utc_now() - timedelta(days=14),
            updated_at=utc_now() - timedelta(days=7)
        )
        db.add(req1)
        db.flush()

        # Seed versions 1 and 2
        v1 = RequirementVersion(
            requirement_id=req1.id,
            version_number=1,
            title=req1.title,
            description="Initial payment webhook idempotency draft.",
            acceptance_criteria="Initial webhook criteria without explicit concurrent thread thresholds.",
            author_id=dev_id,
            change_description="Initial specification baseline",
            created_at=utc_now() - timedelta(days=14)
        )
        v2 = RequirementVersion(
            requirement_id=req1.id,
            version_number=2,
            title=req1.title,
            description=req1.description,
            acceptance_criteria=req1.acceptance_criteria,
            author_id=qm_id,
            change_description="Added mandatory 50-thread concurrent stress testing criteria to acceptance rules.",
            created_at=utc_now() - timedelta(days=7)
        )
        db.add_all([v1, v2])

    # B. Approved requirement (REQ-01-002)
    req2 = db.query(Requirement).filter(Requirement.requirement_code == "REQ-01-002").first()
    if not req2:
        req2 = Requirement(
            requirement_code="REQ-01-002",
            project_id=sample_project.id,
            title="Shopping Cart Server-Side Price & Coupon Validation",
            description="All cart subtotal calculations, shipping rates, and coupon discount percentages must be verified strictly on server-side pricing services prior to creating payment intents.",
            acceptance_criteria="1. Any client-sent price parameters must be discarded.\n2. Coupon codes must validate expiration date and usage limits.\n3. Discrepancy > $0.00 halts checkout immediately.",
            category="checkout",
            priority="high",
            risk_level="medium",
            quality_factor="correctness",
            quality_objective_id=obj_map.get("correctness", None).id if obj_map.get("correctness") else None,
            is_mandatory=True,
            current_version=1,
            created_by=dev_id,
            assigned_to=qm_id,
            approval_status="approved",
            review_status="passed",
            review_comments="Approved: Server-side pricing enforcement verified.",
            created_at=utc_now() - timedelta(days=10),
            updated_at=utc_now() - timedelta(days=8)
        )
        db.add(req2)
        db.flush()
        db.add(RequirementVersion(
            requirement_id=req2.id,
            version_number=1,
            title=req2.title,
            description=req2.description,
            acceptance_criteria=req2.acceptance_criteria,
            author_id=dev_id,
            change_description="Initial baseline specification",
            created_at=utc_now() - timedelta(days=10)
        ))

    # C. Requirement Awaiting Review (REQ-01-003)
    req3 = db.query(Requirement).filter(Requirement.requirement_code == "REQ-01-003").first()
    if not req3:
        req3 = Requirement(
            requirement_code="REQ-01-003",
            project_id=sample_project.id,
            title="Flash Sale Atomic Inventory Decrement & Row-Level Lock",
            description="During high-concurrency product promotions, the stock decrement query must lock the product inventory row using SELECT FOR UPDATE to prevent overselling.",
            acceptance_criteria="1. Inventory decrement must run in atomic transaction.\n2. Stock < ordered quantity raises OutOfStockException.\n3. Max hold timeout of 5 minutes.",
            category="inventory",
            priority="high",
            risk_level="high",
            quality_factor="data_integrity",
            quality_objective_id=obj_map.get("data_integrity", None).id if obj_map.get("data_integrity") else None,
            is_mandatory=True,
            current_version=1,
            created_by=dev_id,
            assigned_to=reviewer_id,
            approval_status="submitted",
            review_status="in_review",
            review_comments="Awaiting formal architecture and database review.",
            created_at=utc_now() - timedelta(days=3),
            updated_at=utc_now() - timedelta(days=1)
        )
        db.add(req3)
        db.flush()
        db.add(RequirementVersion(
            requirement_id=req3.id,
            version_number=1,
            title=req3.title,
            description=req3.description,
            acceptance_criteria=req3.acceptance_criteria,
            author_id=dev_id,
            change_description="Initial draft submitted for review",
            created_at=utc_now() - timedelta(days=3)
        ))

    # D. Rejected Requirement with reviewer comments (REQ-01-004)
    req4 = db.query(Requirement).filter(Requirement.requirement_code == "REQ-01-004").first()
    if not req4:
        req4 = Requirement(
            requirement_code="REQ-01-004",
            project_id=sample_project.id,
            title="Client-Side Credit Card Number & CVV Storage for Express Checkout",
            description="Store customer primary account numbers (PAN) and CVV codes locally in browser LocalStorage to skip card entry on repeat checkout.",
            acceptance_criteria="1. Save encrypted PAN in local storage.\n2. Auto-fill CVV on checkout page.",
            category="security",
            priority="critical",
            risk_level="high",
            quality_factor="security",
            quality_objective_id=obj_map.get("security", None).id if obj_map.get("security") else None,
            is_mandatory=True,
            current_version=1,
            created_by=dev_id,
            assigned_to=reviewer_id,
            approval_status="rejected",
            review_status="failed",
            review_comments="REJECTED by Security Architecture: Storing raw primary account numbers or CVVs on client device directly violates PCI-DSS Requirement 3.2. Must use tokenized vault tokens from payment processor.",
            created_at=utc_now() - timedelta(days=5),
            updated_at=utc_now() - timedelta(days=4)
        )
        db.add(req4)
        db.flush()
        db.add(RequirementVersion(
            requirement_id=req4.id,
            version_number=1,
            title=req4.title,
            description=req4.description,
            acceptance_criteria=req4.acceptance_criteria,
            author_id=dev_id,
            change_description="Draft submitted",
            created_at=utc_now() - timedelta(days=5)
        ))
    db.commit()

    # 5. Design Reviews
    # A. Completed & Approved Design Review (DR-01-001)
    dr1 = db.query(Review).filter(Review.review_code == "DR-01-001").first()
    if not dr1:
        dr1 = Review(
            review_code="DR-01-001",
            project_id=sample_project.id,
            review_type="design",
            title="Architecture Review: Payment Webhook Ingestion & Distributed Lock",
            target_ref=req1.requirement_code if req1 else "REQ-01-001",
            requirement_id=req1.id if req1 else 1,
            reviewer_id=reviewer_id,
            status="passed",
            outcome="approved",
            comments="Architecture baselined. Mutex lock pattern and database schema satisfy reliability standards.",
            is_baselined=True,
            created_at=utc_now() - timedelta(days=12),
            completion_time=utc_now() - timedelta(days=10)
        )
        db.add(dr1)
        db.flush()
        for cat, name, desc, mand in DEFAULT_DESIGN_CHECKLIST:
            db.add(ReviewChecklistItem(
                review_id=dr1.id,
                category=cat,
                checklist_description=f"{name}: {desc}",
                is_mandatory=mand,
                review_result="pass",
                comments="Verified in architectural diagram and sequence flow.",
                reviewer_id=reviewer_id
            ))

    # B. Design Review with Incomplete Checklist (DR-01-002)
    dr2 = db.query(Review).filter(Review.review_code == "DR-01-002").first()
    if not dr2:
        dr2 = Review(
            review_code="DR-01-002",
            project_id=sample_project.id,
            review_type="design",
            title="Architecture Review: Flash Sale Distributed Locking & Cache",
            target_ref=req3.requirement_code if req3 else "REQ-01-003",
            requirement_id=req3.id if req3 else 3,
            reviewer_id=reviewer_id,
            status="in_progress",
            outcome=None,
            comments="Review in progress. Concurrency stress analysis outstanding.",
            is_baselined=False,
            created_at=utc_now() - timedelta(days=2)
        )
        db.add(dr2)
        db.flush()
        for i, (cat, name, desc, mand) in enumerate(DEFAULT_DESIGN_CHECKLIST):
            res = "pass" if i < 4 else ("fail" if i == 5 else "pending")
            comm = "Passed initial inspection" if res == "pass" else ("Missing circuit breaker specification" if res == "fail" else None)
            db.add(ReviewChecklistItem(
                review_id=dr2.id,
                category=cat,
                checklist_description=f"{name}: {desc}",
                is_mandatory=mand,
                review_result=res,
                comments=comm,
                reviewer_id=reviewer_id if res != "pending" else None
            ))
    db.commit()

    # 6. Development Tasks
    # A. Completed task (TASK-01-001)
    task1 = db.query(DevTask).filter(DevTask.task_code == "TASK-01-001").first()
    if not task1:
        task1 = DevTask(
            task_code="TASK-01-001",
            project_id=sample_project.id,
            requirement_id=req1.id if req1 else 1,
            title="Implement Distributed Mutex Lock for Payment Webhook Ingestion",
            description="Develop Redis distributed locking middleware using Redlock algorithm to ensure single-execution semantics for payment webhook payloads.",
            developer_id=dev_id,
            priority="critical",
            due_date=utc_now() - timedelta(days=5),
            code_reference="https://github.com/smartqms/ecomm-core/pull/102",
            status="completed",
            review_status="passed",
            created_at=utc_now() - timedelta(days=10)
        )
        db.add(task1)
        db.flush()

    # B. Task in code review (TASK-01-002)
    task2 = db.query(DevTask).filter(DevTask.task_code == "TASK-01-002").first()
    if not task2:
        task2 = DevTask(
            task_code="TASK-01-002",
            project_id=sample_project.id,
            requirement_id=req2.id if req2 else 2,
            title="Implement Server-Side Price Verification & Coupon Engine",
            description="Build pricing validation interceptor that validates catalog prices directly from PostgreSQL before token charge creation.",
            developer_id=dev_id,
            priority="high",
            due_date=utc_now() + timedelta(days=3),
            code_reference="https://github.com/smartqms/ecomm-core/pull/105",
            status="code_review",
            review_status="needed",
            created_at=utc_now() - timedelta(days=4)
        )
        db.add(task2)
        db.flush()
    db.commit()

    # 7. Code Reviews
    # A. Completed Code Review (CR-01-001)
    cr1 = db.query(Review).filter(Review.review_code == "CR-01-001").first()
    if not cr1:
        cr1 = Review(
            review_code="CR-01-001",
            project_id=sample_project.id,
            review_type="code",
            title="Code Review for PR #102: Redis Mutex Lock on Webhook Ingestion",
            target_ref="PR #102",
            requirement_id=req1.id if req1 else 1,
            task_id=task1.id if task1 else 1,
            reviewer_id=reviewer_id,
            status="passed",
            outcome="approved",
            comments="PR approved. Distributed mutex release in finally block ensures lock recovery even during abnormal crashes.",
            is_baselined=False,
            created_at=utc_now() - timedelta(days=8),
            completion_time=utc_now() - timedelta(days=6)
        )
        db.add(cr1)
        db.flush()
        if task1:
            task1.review_id = cr1.id
        for cat, name, desc, mand in DEFAULT_CODE_CHECKLIST:
            db.add(ReviewChecklistItem(
                review_id=cr1.id,
                category=cat,
                checklist_description=f"{name}: {desc}",
                is_mandatory=mand,
                review_result="pass",
                comments="Verified in PR diff",
                reviewer_id=reviewer_id
            ))

    # B. In-Progress Code Review (CR-01-002)
    cr2 = db.query(Review).filter(Review.review_code == "CR-01-002").first()
    if not cr2:
        cr2 = Review(
            review_code="CR-01-002",
            project_id=sample_project.id,
            review_type="code",
            title="Code Review for PR #105: Cart Coupon Recalculation Engine",
            target_ref="PR #105",
            requirement_id=req2.id if req2 else 2,
            task_id=task2.id if task2 else 2,
            reviewer_id=reviewer_id,
            status="in_progress",
            outcome=None,
            comments="Under active review by Marcus Vance.",
            is_baselined=False,
            created_at=utc_now() - timedelta(days=2)
        )
        db.add(cr2)
        db.flush()
        if task2:
            task2.review_id = cr2.id
        for i, (cat, name, desc, mand) in enumerate(DEFAULT_CODE_CHECKLIST):
            res = "pass" if i < 5 else "pending"
            db.add(ReviewChecklistItem(
                review_id=cr2.id,
                category=cat,
                checklist_description=f"{name}: {desc}",
                is_mandatory=mand,
                review_result=res,
                comments="Validated against test suite" if res == "pass" else None,
                reviewer_id=reviewer_id if res == "pass" else None
            ))
    db.commit()
    # 8. Seed RDM (Requirements Development & Management) Demonstration Data
    seed_rdm_demo_data(db, sample_project.id)
    print("  [+] Seeded Phase 3 e-commerce demonstration data (objectives, requirements, reviews, tasks, matrix, RDM).")

def seed_rdm_demo_data(db: Session, project_id: int = 1):
    """Seed comprehensive, realistic e-commerce Requirements Development & Management data."""
    import hashlib
    import json
    from app.models.rdm import (
        RDMWorkflow, RequirementProvider, CustomerArtifactReviewLog, ElicitationPlan, ElicitationSession, ConflictLog,
        AssumptionRisk, PrototypeRecord, RDMChecklistItem, SRSBaseline,
        AnalysisFlag, ImpactEstimation, ChangeRequest, MilestoneReview,
    )
    from app.routers.rdm import DEFAULT_CHECKLIST_CONFIG

    admin_user = db.query(User).filter(User.username == "admin").first()
    qm_user = db.query(User).filter(User.username == "qamanager").first() or admin_user
    dev_user = db.query(User).filter(User.username == "developer").first() or admin_user
    reviewer_user = db.query(User).filter(User.username == "reviewer").first() or admin_user
    tester_user = db.query(User).filter(User.username == "tester").first() or admin_user

    # 1. RDM Workflow
    wf = db.query(RDMWorkflow).filter(RDMWorkflow.project_id == project_id).first()
    if not wf:
        wf = RDMWorkflow(
            project_id=project_id,
            current_stage="E",
            stage_a_completed_at=utc_now() - timedelta(days=20),
            stage_b_completed_at=utc_now() - timedelta(days=15),
            stage_c_completed_at=utc_now() - timedelta(days=10),
            stage_d_completed_at=utc_now() - timedelta(days=5),
            stage_e_active=True,
            lead_ba_id=dev_user.id,
            ba_team_ids=json.dumps([dev_user.id]),
            acceptance_criteria_policy="All specifications require unambiguous Given-When-Then criteria, zero ambiguous terms, and quantitative verification metrics.",
            acceptance_criteria_status="approved",
            acceptance_criteria_approved_by_id=qm_user.id,
            acceptance_criteria_approved_at=utc_now() - timedelta(days=20),
        )
        db.add(wf)
        db.commit()
        db.refresh(wf)
    else:
        wf.current_stage = "E"
        wf.stage_e_active = True
        wf.lead_ba_id = dev_user.id
        wf.acceptance_criteria_status = "approved"
        wf.acceptance_criteria_approved_by_id = qm_user.id
        wf.acceptance_criteria_approved_at = utc_now() - timedelta(days=20)
        db.commit()

    # 2. Requirement Providers (4 providers)
    providers_seed = [
        ("Sarah Jenkins", "Acme E-Commerce Inc.", "VP of Product / E-Commerce Operations", "sarah.jenkins@acme-ecom.com", "VP of Product", "customer site", "Mon-Wed 09:00-17:00 EST", True),
        ("Dr. Marcus Vance", "Global Payments Architecture Group", "Principal Payment Systems & Fraud Architect", "m.vance@payments-arch.org", "Principal Payment Systems Architect", "remote", "Tue-Thu 13:00-18:00 UTC", True),
        ("Rachel Adams", "Worldwide Logistics Consortium", "Director of Warehousing, Inventory & Compliance", "r.adams@logistics-intl.com", "Director of Warehousing & Compliance", "customer site", "Daily 08:00-16:00 CST", True),
        ("David Kim", "OmniChannel Support Partners", "Director of Customer Support & Returns", "david.kim@omnichannel-support.com", "Director of Customer Support & Returns", "remote", "Mon-Fri 10:00-14:00 PST", True),
    ]
    created_providers = []
    for name, org, area, email, role, loc, avail, mand in providers_seed:
        p = db.query(RequirementProvider).filter(
            RequirementProvider.rdm_workflow_id == wf.id,
            RequirementProvider.name == name
        ).first()
        if not p:
            p = RequirementProvider(
                rdm_workflow_id=wf.id,
                name=name,
                organization=org,
                area_of_knowledge=area,
                contact_email=email,
                role=role,
                location=loc,
                availability=avail,
                is_mandatory=mand,
                created_by=qm_user.id,
                created_at=utc_now() - timedelta(days=25)
            )
            db.add(p)
            db.flush()
        else:
            p.role = role
            p.location = loc
            p.availability = avail
            p.is_mandatory = mand
        created_providers.append(p)
    db.commit()

    # 3. Customer Artifact Review Logs (2 logs)
    artifact_reviews_seed = [
        (
            "Legacy POS & Payment Gateway Integration Spec v2.1",
            dev_user.id,
            "Identified strict requirement for webhook idempotency deduplication window (300s) and timeout auto-recovery protocol.",
            "Dr. Marcus Vance (Payments Architect), REQ-ECOM-001, REQ-ECOM-002",
            utc_now() - timedelta(days=24)
        ),
        (
            "Warehouse ERP REST/Batch Sync Contract v1.4",
            dev_user.id,
            "Discovered 500ms sync delay between POS order placement and ERP inventory reservation; requires optimistic locking and nightly reconciliation.",
            "Rachel Adams (Logistics Director), REQ-ECOM-008, REQ-ECOM-020",
            utc_now() - timedelta(days=23)
        ),
    ]
    for artifact, rev_id, findings, revealed, r_date in artifact_reviews_seed:
        art_log = db.query(CustomerArtifactReviewLog).filter(
            CustomerArtifactReviewLog.rdm_workflow_id == wf.id,
            CustomerArtifactReviewLog.artifact_received == artifact
        ).first()
        if not art_log:
            db.add(CustomerArtifactReviewLog(
                rdm_workflow_id=wf.id,
                artifact_received=artifact,
                reviewer_id=rev_id,
                reviewer_name="Developer / Analyst",
                reviewer_role="Lead BA",
                findings=findings,
                providers_or_requirements_revealed=revealed,
                review_date=r_date,
                created_at=r_date
            ))
    db.commit()

    # 4. Elicitation Plans (4 plans, one per provider)
    plans_seed = [
        (created_providers[0].id, "workshop", "customer site", "Sarah Jenkins (VP Product), Lead BA, UX Designer", "Define checkout UX, cart retention, and promotion discount calculations", utc_now() - timedelta(days=22), "Checkout, cart integrity, and promotions workshop with business owners."),
        (created_providers[1].id, "interview", "remote", "Dr. Marcus Vance (Payments Architect), Lead BA, Technical Architect", "Specify payment webhook retry protocol, idempotency keys, and zero-PAN PCI compliance", utc_now() - timedelta(days=20), "Payment gateway webhook latency, idempotency tokens, and PCI-DSS compliance."),
        (created_providers[2].id, "document_analysis", "customer site", "Rachel Adams (Logistics Director), Lead BA, Systems Integrator", "Analyze ERP inventory reservation APIs and SLA routing mechanisms", utc_now() - timedelta(days=18), "Warehouse ERP batch API interfaces and regional courier SLAs."),
        (created_providers[3].id, "prototype_walkthrough", "remote", "David Kim (Customer Support Director), Lead BA, Frontend Engineer", "Evaluate RMA self-service portal and order tracking accuracy", utc_now() - timedelta(days=16), "Customer returns portal usability and automated return label generation."),
    ]
    for pid, tech, loc, parts, obj, sdate, notes in plans_seed:
        plan = db.query(ElicitationPlan).filter(
            ElicitationPlan.rdm_workflow_id == wf.id,
            ElicitationPlan.provider_id == pid,
            ElicitationPlan.technique == tech
        ).first()
        if not plan:
            db.add(ElicitationPlan(
                rdm_workflow_id=wf.id,
                provider_id=pid,
                technique=tech,
                location=loc,
                participants=parts,
                objective=obj,
                status="completed",
                scheduled_date=sdate,
                owner_id=dev_user.id,
                acceptance_criteria_defined=True,
                plan_approved_by=qm_user.id,
                plan_approved_at=sdate + timedelta(days=1),
                notes=notes,
                version=1,
                created_at=sdate - timedelta(days=2)
            ))
        else:
            plan.location = loc
            plan.participants = parts
            plan.objective = obj
            plan.status = "completed"
            plan.plan_approved_by = qm_user.id
            plan.plan_approved_at = sdate + timedelta(days=1)
    db.commit()

    # 5. Elicitation Sessions (6 sessions)
    sessions_seed = [
        (
            "SES-RDM-01",
            "Checkout Experience & Cart Lifecycle",
            created_providers[0].id,
            utc_now() - timedelta(days=21),
            "Sarah Jenkins (VP Product), Lead BA, UX Specialist",
            json.dumps([{"need": "Seamless one-page checkout with clear order summary", "unstated": False}, {"need": "Automatic cart recovery for dropped sessions", "unstated": True}]),
            "Sub-3-second page load during checkout under peak load",
            "Must support guest checkout without mandatory password creation",
            "Google Maps Geocoding API for address autocompletion",
            "Should guest cart persist across browser restarts via cookie?",
            "Verify cookie consent compliance under GDPR for persistent cart IDs.",
            "REQ-ECOM-006, REQ-ECOM-010, REQ-ECOM-016"
        ),
        (
            "SES-RDM-02",
            "Payment Webhook & Duplicate Submit Guard",
            created_providers[1].id,
            utc_now() - timedelta(days=20),
            "Dr. Marcus Vance (Payments Architect), Lead BA, Backend Security Lead",
            json.dumps([{"need": "Strict guarantee against duplicate customer card charges", "unstated": False}, {"need": "Graceful idempotency token replay handling", "unstated": True}]),
            "Duplicate webhooks return HTTP 200 without charging customer twice",
            "Zero cardholder PAN or CVV storage in application databases",
            "Stripe & Adyen Payment Webhook Gateways",
            "What is maximum webhook retry window from Adyen (up to 72 hours)?",
            "Configure Redis idempotency TTL to 72 hours minimum.",
            "REQ-ECOM-001, REQ-ECOM-007"
        ),
        (
            "SES-RDM-03",
            "Payment Timeout, Auto-Recovery & Instant Refund",
            created_providers[1].id,
            utc_now() - timedelta(days=19),
            "Dr. Marcus Vance, Lead BA, Reliability Engineer",
            json.dumps([{"need": "Automatic reconciliation for transactions stuck in pending status", "unstated": False}, {"need": "Instant refund initiation upon customer cancellation", "unstated": True}]),
            "Transactions resolved or marked expired within 60 seconds",
            "Must comply with card network chargeback response rules",
            "Payment Gateway Reconciliation API",
            "Can refund API return synchronous failure if issuing bank is offline?",
            "Implement asynchronous refund queue with exponential backoff retry.",
            "REQ-ECOM-002, REQ-ECOM-003"
        ),
        (
            "SES-RDM-04",
            "Warehouse ERP Sync & Stock Reservation",
            created_providers[2].id,
            utc_now() - timedelta(days=18),
            "Rachel Adams (Logistics Director), Lead BA, ERP Specialist",
            json.dumps([{"need": "Real-time stock reservation while cart is in active checkout", "unstated": False}, {"need": "Prevention of overselling during high-concurrency flash sales", "unstated": True}]),
            "Stock holds release automatically after 10 minutes of inactivity",
            "ERP batch sync frequency limited to 15-minute polling windows",
            "SAP / NetSuite Warehouse ERP Connector",
            "How to handle physical inventory damaged during picker packing?",
            "Add safety buffer margin of 2% on fast-moving SKUs.",
            "REQ-ECOM-008, REQ-ECOM-009, REQ-ECOM-020"
        ),
        (
            "SES-RDM-05",
            "Order Delivery State Machine & Routing SLAs",
            created_providers[2].id,
            utc_now() - timedelta(days=17),
            "Rachel Adams, Lead BA, Logistics Integrator",
            json.dumps([{"need": "End-to-end delivery tracking with verifiable milestone transitions", "unstated": False}, {"need": "Dynamic carrier selection based on delivery SLA and zip code", "unstated": True}]),
            "Customers receive real-time notifications at each milestone",
            "Support multiple regional carriers (FedEx, UPS, DHL)",
            "Carrier Webhook Multi-Tenant Dispatcher",
            "What happens if carrier webhook is missed or delayed?",
            "Add scheduled hourly carrier polling job for active in-transit shipments.",
            "REQ-ECOM-011, REQ-ECOM-012, REQ-ECOM-018"
        ),
        (
            "SES-RDM-06",
            "Customer Returns, RMA Self-Service & Catalog Accuracy",
            created_providers[3].id,
            utc_now() - timedelta(days=16),
            "David Kim (Support Director), Lead BA, Customer Portal Dev",
            json.dumps([{"need": "Self-service return authorization with instant printable return label", "unstated": False}, {"need": "Synchronized multi-currency prices reflecting central bank daily rates", "unstated": True}]),
            "Return requests validated against 14-day purchase window",
            "Restricted return items (perishables, final sale) must be blocked automatically",
            "Returns Portal & Carrier Reverse-Logistics API",
            "Who covers return shipping fees for defective vs change-of-mind items?",
            "Default defective items to prepaid merchant label; change-of-mind deducts $5 fee.",
            "REQ-ECOM-014, REQ-ECOM-015, REQ-ECOM-019"
        ),
    ]
    created_sessions = {}
    for code, title, prov_id, s_date, parts, needs, exps, constr, ext_if, oq, fu, res_reqs in sessions_seed:
        sess = db.query(ElicitationSession).filter(
            ElicitationSession.rdm_workflow_id == wf.id,
            ElicitationSession.session_code == code
        ).first()
        if not sess:
            sess = ElicitationSession(
                rdm_workflow_id=wf.id,
                provider_id=prov_id,
                session_code=code,
                title=title,
                date=s_date,
                participants=parts,
                needs=needs,
                expectations=exps,
                constraints=constr,
                external_interfaces=ext_if,
                open_questions=oq,
                follow_ups=fu,
                resulting_requirements=res_reqs,
                created_at=s_date
            )
            db.add(sess)
            db.flush()
        else:
            sess.title = title
            sess.participants = parts
            sess.needs = needs
            sess.expectations = exps
            sess.constraints = constr
            sess.external_interfaces = ext_if
            sess.open_questions = oq
            sess.follow_ups = fu
            sess.resulting_requirements = res_reqs
        created_sessions[code] = sess
    db.commit()

    # 6. Conflict Log (resolved coupon conflict)
    conflict = db.query(ConflictLog).filter(ConflictLog.rdm_workflow_id == wf.id).first()
    if not conflict:
        db.add(ConflictLog(
            rdm_workflow_id=wf.id,
            req_a_code="REQ-ECOM-004",
            req_b_code="REQ-ECOM-005",
            conflict_description="Stacking conflict: Customer applying both a 15% sitewide discount and a $10 manufacturer coupon on clearance items resulted in negative cart value.",
            resolution="Established mathematical precedence: Manufacturer fixed coupon applies first to line items; sitewide percentage coupon applies to post-discount total. Minimum net payable amount clamped to $0.01.",
            decided_by_id=qm_user.id,
            decided_by_name="Dr. Marcus Vance & Sarah Jenkins",
            status="resolved",
            created_at=utc_now() - timedelta(days=17),
            resolved_at=utc_now() - timedelta(days=16)
        ))
        db.commit()
    else:
        conflict.decided_by_name = "Dr. Marcus Vance & Sarah Jenkins"
        db.commit()

    # 7. Assumptions & Risks (2 assumptions, 2 risks)
    assumptions_risks_seed = [
        ("assumption", "Payment gateway provider (Stripe/Adyen) maintains 99.99% webhook delivery SLA with idempotency key echo.", "High platform reliability", "Establish fallback polling queue", utc_now() - timedelta(days=16), "Sarah Jenkins (Acme VP Product)", created_providers[0].id, "Sarah Jenkins", utc_now() - timedelta(days=16)),
        ("assumption", "Warehouse ERP updates inventory stock counts within 500ms of successful checkout tokenization.", "Near-instant inventory availability", "Add client-side optimistic reservation timer", utc_now() - timedelta(days=16), "Rachel Adams (Logistics Director)", created_providers[2].id, "Rachel Adams", utc_now() - timedelta(days=16)),
        ("risk", "High-concurrency flash sales trigger inventory overselling without distributed mutex locks.", "Financial loss, reputational damage, order cancellations", "Deploy Redis distributed Redlock on SKU inventory decrement", utc_now() - timedelta(days=15), "Sarah Jenkins (Acme VP Product)", created_providers[0].id, "Sarah Jenkins", utc_now() - timedelta(days=15)),
        ("risk", "Webhook network retries cause customer double-deduction if webhook receiver lacks database unique constraint.", "Critical compliance penalty, unauthorized charges", "Enforce compound unique index on (payment_provider, transaction_id)", utc_now() - timedelta(days=15), "Dr. Marcus Vance (Payments Architect)", created_providers[1].id, "Dr. Marcus Vance", utc_now() - timedelta(days=15)),
    ]
    for rtype, desc, imp, mit, comm_on, ack, prov_id, prov_name, ack_at in assumptions_risks_seed:
        ar = db.query(AssumptionRisk).filter(
            AssumptionRisk.rdm_workflow_id == wf.id,
            AssumptionRisk.description == desc
        ).first()
        if not ar:
            db.add(AssumptionRisk(
                rdm_workflow_id=wf.id,
                record_type=rtype,
                description=desc,
                impact=imp,
                mitigation=mit,
                owner_id=dev_user.id,
                communicated_on=comm_on,
                communicated_by_id=qm_user.id,
                communicated_by_name="Sarah Jenkins",
                communicated_to_provider_id=prov_id,
                communicated_to_provider_name=prov_name,
                acknowledged_by=ack,
                acknowledged_at=ack_at,
                created_at=comm_on - timedelta(days=1)
            ))
        else:
            ar.communicated_by_id = qm_user.id
            ar.communicated_by_name = "Sarah Jenkins"
            ar.communicated_to_provider_id = prov_id
            ar.communicated_to_provider_name = prov_name
            ar.acknowledged_at = ack_at
    db.commit()

    # 8. Prototypes (v0.9 rejected with open item, v1.0 accepted)
    proto_rej = db.query(PrototypeRecord).filter(
        PrototypeRecord.rdm_workflow_id == wf.id,
        PrototypeRecord.title.like("%v0.9%")
    ).first()
    if not proto_rej:
        db.add(PrototypeRecord(
            rdm_workflow_id=wf.id,
            title="Interactive Checkout & Payment Simulator v0.9 (Pre-Release Prototype)",
            description_or_link="https://prototype.smartqms.local/checkout-simulator-v0.9",
            feedback="Customer rejected: Missing clear duplicate submission warning and 30s countdown on payment submission button.",
            status="rejected",
            rejection_open_item="Add disabled submit state with 30s countdown and visual spinner to prevent double-clicking.",
            linked_requirements="REQ-ECOM-001, REQ-ECOM-006",
            reviewed_by_customer="Sarah Jenkins (Acme VP Product)",
            created_at=utc_now() - timedelta(days=18),
            updated_at=utc_now() - timedelta(days=17)
        ))
        db.commit()

    proto_acc = db.query(PrototypeRecord).filter(
        PrototypeRecord.rdm_workflow_id == wf.id,
        PrototypeRecord.title.like("%v1.0%")
    ).first()
    if not proto_acc:
        db.add(PrototypeRecord(
            rdm_workflow_id=wf.id,
            title="Interactive Checkout & Payment Simulator v1.0 (Production Candidate)",
            description_or_link="https://prototype.smartqms.local/checkout-simulator-v1.0",
            feedback="Customer approved payment modal, 30s countdown, and webhook retry indicator.",
            status="accepted",
            linked_requirements="REQ-ECOM-001, REQ-ECOM-006",
            reviewed_by_customer="Sarah Jenkins (Acme VP Product)",
            created_at=utc_now() - timedelta(days=14),
            updated_at=utc_now() - timedelta(days=13)
        ))
        db.commit()

    # 9. Seed 20 Requirements in the Project with full SRS template attributes
    # Format: (code, title, statement, req_type, prio, sev, obj_id, prov_idx, sess_code, rationale, actors, pre, main, alt, post, target, deps)
    ecom_reqs = [
        (
            "REQ-ECOM-001",
            "Idempotent Payment Webhook Ingestion Guard",
            "The system shall detect duplicate payment webhook callbacks using the gateway transaction_id within a 300-second sliding window and discard duplicate charge attempts, returning HTTP 200.",
            "functional", "Must", "critical", 1, 1, "SES-RDM-02",
            "Payment gateways retry webhooks on transient network latency; duplicate execution causes double-charging and compliance violations.",
            "Payment Gateway, Webhook Listener",
            "Payment authorization request initiated by customer.",
            "1. Webhook callback arrives. 2. System checks transaction_id in Redis mutex lock. 3. System records payment transaction. 4. Returns HTTP 200 OK.",
            "2a. Transaction_id already exists in database: log duplicate receipt, discard payload, return HTTP 200 OK with duplicate flag.",
            "Payment state baselined; order unlocked for warehouse dispatch.",
            "Zero duplicate charges; webhook processing latency < 200ms",
            "None"
        ),
        (
            "REQ-ECOM-002",
            "Payment Gateway Timeout & Auto-Recovery Protocol",
            "The system shall query payment gateway reconciliation status automatically for any order hanging in pending status for greater than 60 seconds and transition it to either confirmed or expired.",
            "functional", "Must", "high", 1, 1, "SES-RDM-03",
            "Customer abandonment during gateway redirects leaves orders in indeterminate state blocking inventory.",
            "Order Settlement Daemon, Payment Gateway API",
            "Order created with payment_status = pending for > 60 seconds.",
            "1. Daemon queries gateway API. 2. Gateway confirms charge. 3. Order status updated to PAID.",
            "2a. Gateway reports charge failed or expired: Order status updated to CANCELLED; reserved inventory released.",
            "Order state resolved deterministically without human intervention.",
            "Reconciliation trigger within 60s; 100% deterministic resolution",
            "REQ-ECOM-001"
        ),
        (
            "REQ-ECOM-003",
            "Automated Instant Customer Refund Processing",
            "The system shall dispatch an automated refund request to the original payment method within 5 seconds of order cancellation for any un-dispatched order.",
            "functional", "Must", "high", 1, 1, "SES-RDM-03",
            "Customer satisfaction requires prompt return of funds upon cancellation prior to fulfillment dispatch.",
            "Customer, Order Settlement Engine, Payment Gateway",
            "Order in PAID status cancelled prior to fulfillment packaging.",
            "1. Cancellation validated. 2. Refund API called. 3. Gateway confirms refund ID. 4. Confirmation email sent.",
            "2a. Payment gateway refund API times out: Retry via dead-letter queue with exponential backoff up to 3 times.",
            "Order transitioned to REFUNDED; customer ledger updated.",
            "Refund dispatch < 5 seconds; 99.9% gateway confirmation",
            "REQ-ECOM-001, REQ-ECOM-002"
        ),
        (
            "REQ-ECOM-004",
            "Sitewide Percentage Coupon Recalculation Engine",
            "The system shall re-evaluate sitewide percentage discount coupons against eligible cart line items upon any cart modification or coupon code submission.",
            "functional", "Should", "medium", 2, 0, "SES-RDM-01",
            "Prevents stale coupon application and ensures discounts apply only to qualifying merchandise.",
            "Shopper, Pricing & Promotion Engine",
            "Shopper has active cart with at least one eligible item.",
            "1. Shopper enters coupon code. 2. Engine validates expiration and category eligibility. 3. Percentage applied to line subtotal.",
            "2a. Coupon code invalid or expired: Return clear error message 'Coupon code has expired or is invalid'.",
            "Cart subtotal, discount total, and net payable updated.",
            "Subtotal recalculation latency < 50ms",
            "None"
        ),
        (
            "REQ-ECOM-005",
            "Manufacturer Fixed-Amount Coupon Deductions",
            "The system shall apply manufacturer fixed-dollar promotional deductions prior to calculating sitewide percentage discounts, clamping net item price to a minimum of $0.01.",
            "functional", "Should", "medium", 2, 0, "SES-RDM-01",
            "Resolves coupon stacking precedence rules and prevents negative checkout balances.",
            "Shopper, Promotion Engine",
            "Manufacturer coupon entered for specific SKU.",
            "1. Fixed dollar discount deducted from SKU unit price. 2. Sitewide discounts applied to remaining balance.",
            "1a. Fixed discount exceeds line total: Clamped to $0.01 minimum payable.",
            "SKU price discounted; manufacturer rebate tracked.",
            "Calculations strictly accurate to 2 decimal places",
            "REQ-ECOM-004"
        ),
        (
            "REQ-ECOM-006",
            "High-Concurrency Checkout Response Time Target (p95 < 3s)",
            "The system shall maintain a 95th-percentile (p95) response time under 3.0 seconds for all checkout completion requests under sustained flash sale load of 500 requests per second.",
            "non_functional", "Must", "high", 1, 0, "SES-RDM-01",
            "Checkout abandonment increases by 7% for every second of latency beyond 3 seconds.",
            "Shopper, Checkout Microservice",
            "Peak flash sale traffic between 100 and 500 RPS.",
            "1. Customer submits checkout form. 2. Service validates inventory, calculates tax, and returns token within 3.0s.",
            "1a. Traffic exceeds 500 RPS: Graceful queueing with position indicator returned to customer.",
            "Order token created without session timeout.",
            "p95 < 3.0 seconds under 500 RPS load",
            "REQ-ECOM-001, REQ-ECOM-008"
        ),
        (
            "REQ-ECOM-007",
            "PCI-DSS Zero-Cardholder Data Storage Standard",
            "The system shall never store, log, or transmit unencrypted Primary Account Numbers (PAN), CVV/CVC codes, or magnetic stripe data in any application database, file, or memory log.",
            "constraint", "Must", "critical", 3, 1, "SES-RDM-02",
            "PCI-DSS Level 1 compliance mandates tokenized payment architectures to eliminate catastrophic data breach liability.",
            "Payment Tokenizer, Application Logging Framework",
            "Customer enters credit card details in hosted client-side iframe.",
            "1. Client iframe sends card details directly to Stripe/Adyen. 2. Gateway returns token. 3. System stores token only.",
            "1a. Unmasked card number detected in inbound API payload: Request rejected immediately with HTTP 400 and security alert.",
            "Zero cardholder data stored; PCI-DSS compliance certified.",
            "0 PAN/CVV records in any database or log",
            "REQ-ECOM-001"
        ),
        (
            "REQ-ECOM-008",
            "Real-Time Stock Reservation During Active Checkout",
            "The system shall place a temporary 10-minute inventory reservation on all cart SKUs when the shopper enters checkout, releasing the reservation automatically if checkout is not completed.",
            "functional", "Must", "high", 1, 2, "SES-RDM-04",
            "Eliminates out-of-stock errors at payment capture by reserving stock while customer enters payment details.",
            "Shopper, Inventory Reservation Service",
            "Shopper clicks 'Proceed to Checkout' with items in stock.",
            "1. System decrements reserved_stock in Redis. 2. 10-minute TTL countdown timer begins. 3. Reservation ID attached to session.",
            "2a. 10 minutes elapse without payment: TTL expires, Redis restores reserved count, shopper notified on return.",
            "Inventory reserved exclusively for session.",
            "Reservation lock acquired within 30ms; TTL accuracy +/- 1s",
            "None"
        ),
        (
            "REQ-ECOM-009",
            "Flash-Sale Concurrent Inventory Mutex Lock",
            "The system shall utilize atomic database decrements or distributed mutex locks (Redlock) to ensure SKU stock counts never drop below zero under concurrent checkout threads.",
            "functional", "Must", "high", 1, 2, "SES-RDM-04",
            "Prevents inventory overselling and costly post-sale order cancellations during flash sales.",
            "Checkout Engine, Distributed Lock Manager",
            "Concurrent checkout submissions for the final available SKU units.",
            "1. Acquire mutex lock on SKU ID. 2. Verify available_stock >= requested_quantity. 3. Decrement available_stock. 4. Release lock.",
            "2a. Available stock is zero: Release lock immediately and return 'Item sold out' notification.",
            "Stock accurately decremented; zero overselling.",
            "0 negative inventory occurrences under 100 concurrent workers",
            "REQ-ECOM-008"
        ),
        (
            "REQ-ECOM-010",
            "Abandoned Cart Notification & Recovery Dispatch",
            "The system shall schedule an automated email recovery notification with a preserved cart restore link 2 hours after a registered customer abandons an active cart.",
            "functional", "Could", "low", 2, 0, "SES-RDM-01",
            "Recovers 12-18% of abandoned carts, driving incremental e-commerce revenue.",
            "Abandoned Cart Worker, Email Service",
            "User cart untouched for 120 minutes with items remaining.",
            "1. Worker detects abandoned timestamp. 2. Generates secure single-sign-on cart restoration token. 3. Sends formatted email.",
            "1a. User has opted out of marketing emails: Skip email dispatch, record suppression in audit log.",
            "Recovery email delivered to customer inbox.",
            "Dispatch within 10 minutes of threshold; 99% email deliverability",
            "None"
        ),
        (
            "REQ-ECOM-011",
            "Real-Time Delivery Tracking & Status Progression",
            "The system shall model and update order fulfillment progression through explicit states: Created -> Paid -> Packed -> Shipped -> Out for Delivery -> Delivered.",
            "functional", "Should", "medium", 1, 2, "SES-RDM-05",
            "Provides customers and support agents with transparent, verifiable shipping progress.",
            "Fulfillment Service, Logistics Carrier Webhook, Shopper",
            "Order has been paid and confirmed.",
            "1. Warehouse packs parcel -> state updated to PACKED. 2. Carrier scans parcel -> state updated to SHIPPED. 3. Milestone webhook updates status.",
            "2a. Carrier reports delivery exception: State updated to DELIVERY_ATTEMPT_FAILED with customer notification.",
            "Order status timeline reflects accurate real-world logistics milestone.",
            "Status updated within 60s of carrier scan",
            "REQ-ECOM-001"
        ),
        (
            "REQ-ECOM-012",
            "Automated Courier Partner Routing SLA Selection",
            "The system shall automatically select the optimal courier partner (FedEx, UPS, DHL) based on destination pin code delivery historical performance and SLA commitments.",
            "functional", "Should", "medium", 1, 2, "SES-RDM-05",
            "Minimizes transit delays and optimizes shipping expenses across regional carrier tiers.",
            "Logistics Dispatch Engine, Carrier APIs",
            "Order packaged in warehouse ready for label generation.",
            "1. Engine evaluates weight, destination zip, and carrier historical SLA score. 2. Selects highest-scoring carrier. 3. Generates shipping label.",
            "2a. Primary carrier API unavailable: Automatically fallback to secondary contracted carrier.",
            "Shipping label generated with tracking barcode.",
            "Routing decision computed < 150ms",
            "REQ-ECOM-011"
        ),
        (
            "REQ-ECOM-013",
            "Tiered Customer Loyalty Rewards Points Accrual",
            "The system shall credit customer loyalty accounts with 1 reward point per $10 spent upon successful payment settlement, redeemable against future purchases.",
            "functional", "Could", "low", 2, 0, "SES-RDM-01",
            "Increases repeat purchase rate and customer lifetime value (LTV).",
            "Shopper, Loyalty Rewards Engine",
            "Order payment confirmed by gateway.",
            "1. Calculate points earned (floor(total_spent / 10)). 2. Credit points to customer loyalty account. 3. Issue rewards receipt email.",
            "1a. Order subsequently refunded: Deduct corresponding accrued points from customer balance.",
            "Points balance credited and reflected in customer account.",
            "Balance updated within 5s of payment settlement",
            "REQ-ECOM-001"
        ),
        (
            "REQ-ECOM-014",
            "Multi-Currency Real-Time Exchange Rate Conversion",
            "The system shall display catalog prices and calculate final checkout charges in the shopper's selected currency using daily exchange rates synchronized from the European Central Bank API.",
            "functional", "Should", "medium", 2, 3, "SES-RDM-06",
            "Eliminates currency conversion surprises for international customers.",
            "Shopper, Currency Service, ECB API",
            "Shopper selects non-USD currency code from country dropdown.",
            "1. System fetches cached exchange rate. 2. Converts catalog prices and displays localized currency symbol.",
            "1a. ECB API sync fails: Use latest valid rate snapshot and log warning alert.",
            "Catalog and cart rendered in selected currency.",
            "Exchange rate cached with 24h TTL; conversion accurate to 2 decimals",
            "None"
        ),
        (
            "REQ-ECOM-015",
            "Dynamic ZIP and Country Tax Calculation Engine",
            "The system shall compute accurate state, municipal, and VAT sales taxes during checkout based on the validated shipping destination address and regional tax tables.",
            "functional", "Must", "high", 2, 3, "SES-RDM-06",
            "Ensures legal compliance with cross-border and regional sales tax collection mandates.",
            "Checkout Engine, Tax Calculation Service",
            "Customer enters and validates shipping address.",
            "1. Query tax jurisdiction by zip/postal code. 2. Calculate tax percentage per taxable item category. 3. Append tax line to order total.",
            "1a. Address outside taxable jurisdiction: Apply 0% tax and display tax exemption notice.",
            "Order total reflects accurate, itemized sales tax.",
            "Tax calculation completed < 100ms",
            "REQ-ECOM-006"
        ),
        (
            "REQ-ECOM-016",
            "Frictionless Guest Checkout with One-Time Security Token",
            "The system shall permit customers to complete purchases as a guest by providing email and shipping details, securing order lookup via cryptographically signed one-time tokens.",
            "functional", "Should", "medium", 1, 0, "SES-RDM-01",
            "Mandatory account registration accounts for 23% of cart abandonments.",
            "Guest Shopper, Identity Token Service",
            "Shopper selects 'Checkout as Guest'.",
            "1. Shopper inputs email and delivery address. 2. System creates guest session with HMAC-signed tracking token. 3. Dispatches order confirmation.",
            "1a. Shopper enters email of existing account: Prompt to login with preserved guest cart.",
            "Guest order completed; tracking link dispatched to email.",
            "Token generation cryptographic SHA-256 with 30-day expiration",
            "REQ-ECOM-006"
        ),
        (
            "REQ-ECOM-017",
            "Automated PDF Invoice Generation & Secure Dispatch",
            "The system shall generate a cryptographically signed PDF tax invoice and email it to the customer within 60 seconds of charge confirmation.",
            "functional", "Should", "medium", 1, 0, "SES-RDM-01",
            "Provides mandatory fiscal proof of purchase and reduces customer support invoice requests.",
            "Invoice PDF Generator, Email Service",
            "Order transitioned to PAID status.",
            "1. Render HTML invoice template with order items, tax, and company VAT ID. 2. Convert to PDF. 3. Email PDF attachment to buyer.",
            "1a. PDF generation worker crashes: Requeue invoice job with exponential backoff up to 3 times.",
            "Customer receives legal tax invoice PDF.",
            "Invoice generated and dispatched < 60 seconds",
            "REQ-ECOM-001, REQ-ECOM-015"
        ),
        (
            "REQ-ECOM-018",
            "Order Cancellation Window Before Warehouse Dispatch",
            "The system shall allow customers to cancel an un-dispatched order via self-service within a 30-minute grace window following payment confirmation.",
            "functional", "Should", "low", 1, 2, "SES-RDM-05",
            "Reduces return shipping logistics costs caused by buyer remorse or accidental ordering.",
            "Customer, Order Management Service",
            "Order placed < 30 minutes ago and status is PAID (not PACKED).",
            "1. Customer clicks 'Cancel Order'. 2. System checks fulfillment status. 3. Sets status to CANCELLED and triggers instant refund.",
            "2a. Order already PACKED or SHIPPED: Cancellation disabled; customer directed to RMA return flow.",
            "Order cancelled and refund queued.",
            "Status checked and updated within 1 second",
            "REQ-ECOM-003, REQ-ECOM-011"
        ),
        (
            "REQ-ECOM-019",
            "Return Merchandise Authorization (RMA) Self-Service Workflow",
            "The system shall enable customers to initiate return requests, submit damage photographs, and receive printable return shipping labels for eligible items within 14 days of delivery.",
            "functional", "Could", "low", 1, 3, "SES-RDM-06",
            "Streamlines customer reverse-logistics while automating defect return inspections.",
            "Customer, Support Portal, Carrier Return API",
            "Order delivered within past 14 calendar days.",
            "1. Customer selects defective items and reason. 2. System validates 14-day window. 3. Issues RMA barcode and printable return shipping label.",
            "2a. Item beyond 14-day return window: Request blocked; customer referred to manufacturer warranty support.",
            "RMA record created; return tracking label issued.",
            "Label generation < 3 seconds",
            "REQ-ECOM-011"
        ),
        (
            "REQ-ECOM-020",
            "Automated Warehouse Batch Reconciliation",
            "The system shall execute a daily scheduled reconciliation job at 02:00 UTC comparing physical warehouse scanner inventory logs with database stock records and flagging discrepancies.",
            "functional", "Should", "medium", 1, 2, "SES-RDM-04",
            "Catches physical inventory shrinkage, lost items, and sync discrepancies before customers encounter stockouts.",
            "Reconciliation Daemon, Warehouse ERP",
            "Daily cron trigger at 02:00 UTC.",
            "1. Fetch ERP scanner inventory snapshot. 2. Compare against product_inventory table. 3. Record variance in reconciliation audit log.",
            "2a. Discrepancy > 5 units detected on any SKU: Create high-priority CAPA audit task for warehouse manager.",
            "Daily inventory reconciliation report generated and archived.",
            "Reconciliation of 50,000 SKUs completed in < 15 minutes",
            "REQ-ECOM-008"
        ),
        (
            "REQ-ECOM-021",
            "Fast and User-Friendly Customer Support Live Chat",
            "The live chat system should be fast, user-friendly, and intuitive to handle customer issues quickly with minimal delays, robust error recovery, and flexible agent assignment as appropriate, etc. All customer support chat queries are handled and resolved efficiently without dropped messages.",
            "non_functional", "Could", "low", 1, 0, "SES-RDM-01",
            "Provides an intuitive chat channel for customers to communicate with support agents.",
            "Customer Support Team",
            "Customer navigates to help portal.",
            "1. User clicks live chat button. 2. Chat connects quickly. 3. System handles conversation.",
            "2a. Chat disconnects: System attempts reconnection as appropriate.",
            "Customer chat session concluded.",
            "handle chat with fast response and high availability",
            "REQ-ECOM-010"
        ),
        (
            "REQ-ECOM-022",
            "Strict Single Coupon Execution Policy",
            "The system must not allow coupon code stacking; only one coupon per order shall be applied with maximum 20% discount on cart subtotal.",
            "functional", "Must", "high", 2, 0, "SES-RDM-01",
            "Enforces strict margin protection by prohibiting multiple coupon redemptions on a single order.",
            "Shopper, Promotion Engine",
            "Shopper attempts to apply promo code during checkout.",
            "1. Shopper inputs coupon code. 2. System verifies no other coupon is applied. 3. Discount applied up to maximum 20%.",
            "2a. Second coupon entered: Reject second coupon code with message 'Only one coupon permitted per checkout session'.",
            "Single coupon code discount applied to cart.",
            "Discount capped at maximum 20%",
            "REQ-ECOM-004"
        ),
    ]

    for (code, title, stmt, rtype, prio, sev, obj_id, prov_idx, sess_code,
         rat, actors, pre, main, alt, post, target, deps) in ecom_reqs:
        existing_r = db.query(Requirement).filter(
            Requirement.project_id == project_id,
            Requirement.requirement_code == code
        ).first()
        prov_id = created_providers[prov_idx].id if prov_idx < len(created_providers) else None
        sess_id = created_sessions.get(sess_code).id if sess_code in created_sessions else None
        source_ref = f"{sess_code} ({created_providers[prov_idx].name})" if prov_idx < len(created_providers) else sess_code

        if not existing_r:
            new_r = Requirement(
                project_id=project_id,
                requirement_code=code,
                title=title,
                statement=stmt,
                description=stmt,
                req_type=rtype,
                priority=prio,
                risk_level=sev,
                approval_status="approved",
                quality_objective_id=obj_id,
                source_provider_id=prov_id,
                source_session_id=sess_id,
                source_reference=source_ref,
                rationale=rat,
                use_case_actors=actors,
                use_case_preconditions=pre,
                use_case_main_flow=main,
                use_case_alternate_flows=alt,
                use_case_postconditions=post,
                quantified_target=target,
                dependencies=deps,
                acceptance_criteria=f"Given an e-commerce order under {title}, When customer or webhook triggers transaction, Then system guarantees: {stmt}",
                created_by=dev_user.id,
                assigned_to=reviewer_user.id,
                is_mandatory=(prio.lower() == "must"),
                is_baselined=True,
                created_at=utc_now() - timedelta(days=20),
                updated_at=utc_now() - timedelta(days=12)
            )
            db.add(new_r)
        else:
            existing_r.statement = stmt
            existing_r.description = stmt
            existing_r.req_type = rtype
            existing_r.priority = prio
            existing_r.source_provider_id = prov_id
            existing_r.source_session_id = sess_id
            existing_r.source_reference = source_ref
            existing_r.rationale = rat
            existing_r.use_case_actors = actors
            existing_r.use_case_preconditions = pre
            existing_r.use_case_main_flow = main
            existing_r.use_case_alternate_flows = alt
            existing_r.use_case_postconditions = post
            existing_r.quantified_target = target
            existing_r.dependencies = deps
            existing_r.acceptance_criteria = f"Given an e-commerce order under {title}, When customer or webhook triggers transaction, Then system guarantees: {stmt}"
            existing_r.is_baselined = True
    db.commit()

    # 10. Review Checklist Items & Signatures
    checklist_items = db.query(RDMChecklistItem).filter(RDMChecklistItem.rdm_workflow_id == wf.id).all()
    if not checklist_items:
        signers = {
            "Content": ("Priya Sharma", "Lead Business Analyst"),
            "Consistency": ("Marcus Vance", "Principal Technical Architect"),
            "Non-functional": ("Elena Rostova", "Senior Test Manager"),
            "Completeness": ("Sarah Jenkins", "Project Manager"),
            "Sign-off": ("Acme VP of Product", "Customer"),
        }
        for idx, (grp, code, text) in enumerate(DEFAULT_CHECKLIST_CONFIG):
            if idx >= len(DEFAULT_CHECKLIST_CONFIG) - 3:
                s_name, s_role, s_time = None, None, None
            else:
                s_name, s_role = signers.get(grp, ("Sarah Jenkins", "Project Manager"))
                s_time = utc_now() - timedelta(days=12)
            db.add(RDMChecklistItem(
                rdm_workflow_id=wf.id,
                group=grp,
                item_code=code,
                item_text=text,
                signed_by_name=s_name,
                signed_by_role=s_role,
                signed_by_user_id=qm_user.id if s_name else None,
                signed_at=s_time,
                version=1
            ))
        db.commit()

    # 11. Signed SRS Baseline v1.0 (with SHA-256 hash snapshot)
    baseline = db.query(SRSBaseline).filter(SRSBaseline.rdm_workflow_id == wf.id).first()
    all_reqs = db.query(Requirement).filter(Requirement.project_id == project_id).all()
    if not baseline:
        snapshot = [
            {"code": r.requirement_code, "title": r.title, "statement": r.statement, "priority": r.priority, "status": r.approval_status}
            for r in all_reqs
        ]
        snap_str = json.dumps(snapshot, sort_keys=True)
        chash = hashlib.sha256(snap_str.encode()).hexdigest()
        baseline = SRSBaseline(
            rdm_workflow_id=wf.id,
            version_label="v1.0",
            signed_by_customer="Sarah Jenkins (Acme VP of Product)",
            signed_at=utc_now() - timedelta(days=11),
            content_hash=chash,
            snapshot_json=snap_str,
            created_by=qm_user.id,
            created_at=utc_now() - timedelta(days=11)
        )
        db.add(baseline)
        db.commit()
        db.refresh(baseline)

    # Link requirements to baseline and ensure full statement/source coverage
    for r in all_reqs:
        r.baseline_id = baseline.id
        r.is_baselined = True
        if not r.statement:
            r.statement = r.description or r.title
        if not r.source_reference:
            r.source_reference = "SES-RDM-01 (Sarah Jenkins)"
            r.source_provider_id = created_providers[0].id
        if not r.req_type:
            r.req_type = "functional"
    db.commit()

    # Run Requirement Linter on all requirements
    from app.core.requirement_linter import lint_requirement
    from app.core.conflict_detector import detect_candidate_conflicts
    from app.models.rdm import ConflictCandidate

    for r in all_reqs:
        req_dict = {
            "id": r.id,
            "requirement_code": r.requirement_code,
            "title": r.title,
            "statement": r.statement,
            "req_type": r.req_type,
            "priority": r.priority,
            "use_case_actors": r.use_case_actors,
            "quantified_target": r.quantified_target,
            "acceptance_criteria": r.acceptance_criteria,
            "source_provider_id": r.source_provider_id,
            "source_session_id": r.source_session_id,
            "source_reference": r.source_reference,
        }
        lint_res = lint_requirement(req_dict)
        r.clarity_score = lint_res["clarity_score"]
        r.lint_findings = json.dumps(lint_res["findings"])
    db.commit()

    # Detect initial candidate conflicts and store into ConflictCandidate table
    req_dicts_for_conflict = [
        {
            "id": r.id,
            "requirement_code": r.requirement_code,
            "title": r.title,
            "statement": r.statement,
            "description": r.description,
            "acceptance_criteria": r.acceptance_criteria,
            "quantified_target": r.quantified_target,
        }
        for r in all_reqs
    ]
    detected_candidates = detect_candidate_conflicts(req_dicts_for_conflict)
    for cand in detected_candidates:
        existing_cand = db.query(ConflictCandidate).filter(
            ConflictCandidate.rdm_workflow_id == wf.id,
            ConflictCandidate.req_a_code == cand["req_a_code"],
            ConflictCandidate.req_b_code == cand["req_b_code"],
            ConflictCandidate.conflict_type == cand["conflict_type"]
        ).first()
        if not existing_cand:
            db.add(ConflictCandidate(
                rdm_workflow_id=wf.id,
                req_a_code=cand["req_a_code"],
                req_b_code=cand["req_b_code"],
                conflict_type=cand["conflict_type"],
                severity=cand.get("severity", "Medium"),
                similarity_score=cand.get("similarity_score", 0.0),
                shared_subject=cand.get("shared_subject"),
                description=cand["description"],
                status="candidate",
                detected_at=utc_now()
            ))
    db.commit()

    # 10. Feasibility Analysis Flags (Stage C)
    for r in db.query(Requirement).filter(Requirement.project_id == project_id).all():
        af = db.query(AnalysisFlag).filter(
            AnalysisFlag.rdm_workflow_id == wf.id,
            AnalysisFlag.requirement_id == r.id
        ).first()
        if not af:
            db.add(AnalysisFlag(
                rdm_workflow_id=wf.id,
                requirement_id=r.id,
                is_complete=True,
                is_feasible=True,
                is_realizable=True,
                is_testable=True,
                tech_arch_doc_ref="ARCH-ECOMM-2026-V1.0",
                design_doc_ref="FDR-ECOMM-CHECKOUT-V1.2",
                test_plan_ref="TEST-PLAN-ECOMM-2026-REL1",
                analysed_by_id=reviewer_user.id,
                analysed_at=utc_now() - timedelta(days=10)
            ))
    db.commit()

    # 11. Impact Estimation (CDO + CEO)
    est = db.query(ImpactEstimation).filter(ImpactEstimation.rdm_workflow_id == wf.id).first()
    if not est:
        db.add(ImpactEstimation(
            rdm_workflow_id=wf.id,
            effort_days=24.0,
            schedule_impact_days=15.0,
            cost_impact=38500.0,
            conflicts_with_projects="Minor staging environment lock during flash sale stress test suite execution.",
            assessed_by_id=qm_user.id,
            assessed_at=utc_now() - timedelta(days=9),
            approved_by_id=admin_user.id,
            approved_at=utc_now() - timedelta(days=8),
            revised_plan_ref="PLAN-ECOMM-2026-REV1",
            status="approved",
            version=1
        ))
        db.commit()

    est_sub = db.query(ImpactEstimation).filter(
        ImpactEstimation.rdm_workflow_id == wf.id,
        ImpactEstimation.status == "submitted"
    ).first()
    if not est_sub:
        from app.core.monte_carlo import run_monte_carlo_simulation
        sim_sub = run_monte_carlo_simulation(14.0, 18.0, 26.0, schedule_weeks=4.0, seed=42)
        db.add(ImpactEstimation(
            rdm_workflow_id=wf.id,
            optimistic_effort=14.0,
            most_likely_effort=18.0,
            pessimistic_effort=26.0,
            expected_effort=18.67,
            contingency_percent=15.0,
            contingency_days=2.8,
            total_effort=21.47,
            effort_days=21.47,
            schedule_weeks=4.0,
            schedule_impact_days=12.0,
            cost_impact=28500.0,
            conflicts_with_projects="Staging cluster lock for international multi-currency stress testing.",
            simulation_seed=42,
            simulation_method="beta-pert",
            simulation_runs=10000,
            simulation_p50_effort=sim_sub["effort"]["p50"],
            simulation_p80_effort=sim_sub["effort"]["p80"],
            simulation_p90_effort=sim_sub["effort"]["p90"],
            simulation_p50_schedule=sim_sub["schedule"]["p50"],
            simulation_p80_schedule=sim_sub["schedule"]["p80"],
            simulation_p90_schedule=sim_sub["schedule"]["p90"],
            simulation_results=json.dumps(sim_sub),
            assessed_by_id=qm_user.id,
            assessed_at=utc_now() - timedelta(days=2),
            status="submitted",
            version=1
        ))
        db.commit()

    # 12. Ensure Releases exist
    rel1 = db.query(Release).filter(Release.release_identifier == "REL-01-001").first()
    if not rel1:
        rel1 = Release(
            release_identifier="REL-01-001",
            project_id=project_id,
            version="Release Candidate 1.0.0-RC1 (Staging)",
            status="BLOCKED",
            target_environment="staging",
            created_at=utc_now() - timedelta(days=7)
        )
        db.add(rel1)
        db.commit()
        db.refresh(rel1)

    rel2 = db.query(Release).filter(Release.release_identifier == "REL-01-002").first()
    if not rel2:
        rel2 = Release(
            release_identifier="REL-01-002",
            project_id=project_id,
            version="Release Candidate 2.0.0-RC1 (Upcoming)",
            status="BLOCKED",
            target_environment="staging",
            created_at=utc_now() - timedelta(days=3)
        )
        db.add(rel2)
        db.commit()
        db.refresh(rel2)

    # 13. Change Requests (1 approved with suspect artifacts, 1 in ccb_review)
    cr1 = db.query(ChangeRequest).filter(ChangeRequest.cr_code == "CR-RDM-001-001").first()
    if not cr1:
        cr1 = ChangeRequest(
            cr_code="CR-RDM-001-001",
            rdm_workflow_id=wf.id,
            target_release_id=rel2.id,
            title="Add Instant One-Click Checkout with Apple Pay & Google Pay",
            description="Integrate digital wallet payment sheet tokens into checkout modal to reduce mobile cart abandonment.",
            reason="Customer telemetry indicates 34% mobile checkout dropoff due to multi-step credit card entry forms.",
            requested_by_id=dev_user.id,
            affected_req_codes="REQ-ECOM-001,REQ-ECOM-006,REQ-ECOM-007",
            priority="high",
            impact_srs=True,
            impact_design=True,
            impact_code=True,
            impact_test_plan=True,
            impact_test_cases=True,
            impact_estimate=True,
            impact_schedule=True,
            status="approved",
            ccb_decision="approved",
            ccb_rationale="Approved unanimously by CCB. High commercial ROI; wallet tokens leverage existing Stripe idempotency engine.",
            ccb_decided_by_ids=json.dumps([qm_user.id, reviewer_user.id, tester_user.id]),
            ccb_decided_at=utc_now() - timedelta(days=4),
            customer_approved_by="Sarah Jenkins (Acme VP Product)",
            customer_approved_at=utc_now() - timedelta(days=3),
            suspect_srs=True,
            suspect_design=True,
            suspect_code=True,
            suspect_test_plan=True,
            suspect_test_cases=True,
            version=2,
            created_at=utc_now() - timedelta(days=6)
        )
        db.add(cr1)

    cr2 = db.query(ChangeRequest).filter(ChangeRequest.cr_code == "CR-RDM-001-002").first()
    if not cr2:
        cr2 = ChangeRequest(
            cr_code="CR-RDM-001-002",
            rdm_workflow_id=wf.id,
            target_release_id=rel2.id,
            title="Dynamic Courier Partner Routing Engine Based on Pin Code Latency",
            description="Automatically route dispatch parcels through FedEx, DHL, or BlueDart based on 7-day average transit telemetry.",
            reason="Reduce transit delays and customer support ticket volume for rural delivery zones.",
            requested_by_id=qm_user.id,
            affected_req_codes="REQ-ECOM-011,REQ-ECOM-012",
            priority="medium",
            impact_srs=True,
            impact_design=True,
            impact_code=True,
            impact_test_plan=False,
            impact_test_cases=False,
            impact_estimate=False,
            impact_schedule=False,
            status="ccb_review",
            version=1,
            created_at=utc_now() - timedelta(days=2)
        )
        db.add(cr2)
    db.commit()

    # 14. Milestone Review (Stage D)
    mr = db.query(MilestoneReview).filter(MilestoneReview.rdm_workflow_id == wf.id).first()
    if not mr:
        db.add(MilestoneReview(
            rdm_workflow_id=wf.id,
            milestone_name="Milestone 1 — Core Checkout & Payment Idempotency Baseline",
            rtm_completeness_pct=85.0,
            gaps_found=json.dumps(["REQ-ECOM-018 pending test case authoring", "REQ-ECOM-019 pending RMA test scenario"]),
            reviewed_by_id=qm_user.id,
            reviewed_at=utc_now() - timedelta(days=5),
            status="completed",
            created_at=utc_now() - timedelta(days=6)
        ))
        db.commit()

    # 15. Defects (Full Transaction Taxonomy)
    if db.query(Defect).count() == 0:
        req_rec1 = db.query(Requirement).filter(Requirement.project_id == project_id).first()
        req_id1 = req_rec1.id if req_rec1 else None
        existing_tc_ids = {tc[0] for tc in db.query(TestCase.id).all()}
        def valid_tc(id_val):
            return id_val if id_val in existing_tc_ids else None

        db.add_all([
            Defect(
                defect_code="DEF-01-001",
                project_id=project_id,
                requirement_id=req_id1,
                test_case_id=valid_tc(4),
                title="Critical: Duplicate Payment Deduction Occurs on Concurrent Webhook Retries",
                description="When payment gateway sends concurrent duplicate webhook notifications for a single checkout, both callback threads proceed past the validation check simultaneously, executing double deduction on customer credit card.",
                category="transaction",
                sub_type="TXN-DUP",
                severity="critical",
                priority="critical",
                affected_module="Payment Gateway / Webhook Handler",
                steps_to_reproduce="Simulate network delay and trigger 2 rapid webhook callbacks.",
                expected_result="Only first callback processes; second rejected as duplicate.",
                actual_result="Both callbacks execute. Card charged twice.",
                assigned_to_id=dev_user.id,
                status="open",
                retest_result="pending",
                phase_injected="Code",
                phase_detected="Test",
                is_production_leakage=0,
                root_cause="Missing idempotency key or unique constraint in database.",
                corrective_action="Add unique database constraint on (payment_provider, transaction_id) and implement idempotency guard.",
                preventive_action="Add duplicate-submit and webhook-replay cases to the design checklist and regression suite."
            ),
            Defect(
                defect_code="DEF-01-002",
                project_id=project_id,
                requirement_id=req_id1,
                test_case_id=valid_tc(2),
                title="Rounding Inconsistency in Cart Subtotal Display with Fractional Coupons",
                description="Applying discount with odd cents caused rounding mismatch between itemized summary and grand total.",
                category="transaction",
                sub_type="TXN-AMT",
                severity="medium",
                priority="medium",
                affected_module="Shopping Cart Service",
                steps_to_reproduce="Apply 15% discount to items with odd cent values.",
                expected_result="Banker's rounding applied consistently.",
                actual_result="1-cent mismatch displayed.",
                assigned_to_id=dev_user.id,
                status="resolved",
                retest_result="Pending",
                phase_injected="Requirements",
                phase_detected="UAT",
                is_production_leakage=0,
                root_cause="Rounding and promotion rules unspecified or untested.",
                corrective_action="Fix the calculation and recompute affected orders.",
                preventive_action="Specify rounding and promotion rules in requirements and add property-based tests.",
                closed_at=utc_now() - timedelta(days=2)
            ),
            Defect(
                defect_code="DEF-01-003",
                project_id=project_id,
                requirement_id=req_id1,
                test_case_id=valid_tc(7),
                title="Admin User Management Missing Rate Limiting on Login Route",
                description="Brute force login attempts on /api/auth/login did not trigger temporary IP lockout.",
                category="security",
                sub_type=None,
                severity="high",
                priority="high",
                affected_module="Authentication Service",
                steps_to_reproduce="Send 20 failed login attempts within 5 seconds.",
                expected_result="HTTP 429 Too Many Requests.",
                actual_result="All attempts processed with 401.",
                assigned_to_id=dev_user.id,
                status="closed",
                retest_result="passed",
                phase_injected="Code",
                phase_detected="Test",
                is_production_leakage=0,
                root_cause="Rate limiting middleware missing on admin routes.",
                corrective_action="Extended rate limiter to all /api/auth routes.",
                preventive_action="Security automated suite updated to test brute-force on all entry points.",
                closed_at=utc_now() - timedelta(days=3)
            ),
            Defect(
                defect_code="DEF-01-004",
                project_id=project_id,
                requirement_id=req_id1,
                test_case_id=valid_tc(1),
                title="Payment Authorization Captured on Gateway But Order Creation Failed on Database Timeout",
                description="Payment captured but database connection timeout caused missing order record.",
                category="transaction",
                sub_type="TXN-FAIL",
                severity="high",
                priority="high",
                affected_module="Payment Gateway / Order Settlement",
                steps_to_reproduce="Inject timeout between gateway capture and order insert.",
                expected_result="Reconciliation hook voids authorization or creates order.",
                actual_result="Payment debited with no order row.",
                assigned_to_id=dev_user.id,
                status="closed",
                retest_result="passed",
                phase_injected="Design",
                phase_detected="Test",
                is_production_leakage=0,
                root_cause="No atomic handling, compensation or reconciliation.",
                corrective_action="Fix the failing step and refund or complete affected orders.",
                preventive_action="Daily payment-to-order reconciliation and an atomic-handling design checklist item.",
                closed_at=utc_now() - timedelta(days=4)
            ),
            Defect(
                defect_code="DEF-01-005",
                project_id=project_id,
                requirement_id=req_id1,
                test_case_id=valid_tc(5),
                title="Order Status Prematurely Marked Shipped While Payment Settlement Pending",
                description="Fulfillment dispatch occurred while payment authorization was pending.",
                category="transaction",
                sub_type="TXN-STATE",
                severity="medium",
                priority="medium",
                affected_module="Fulfillment Service",
                steps_to_reproduce="Dispatch order with asynchronous pending payment.",
                expected_result="Fulfillment blocked until payment captured.",
                actual_result="Order shipped while payment pending.",
                assigned_to_id=dev_user.id,
                status="closed",
                retest_result="passed",
                phase_injected="Design",
                phase_detected="Test",
                is_production_leakage=0,
                root_cause="State machine not designed or enforced.",
                corrective_action="Repair invalid transitions and stuck orders.",
                preventive_action="Formal state machine reviewed at every design baseline.",
                closed_at=utc_now() - timedelta(days=5)
            ),
            Defect(
                defect_code="DEF-01-006",
                project_id=project_id,
                requirement_id=req_id1,
                test_case_id=valid_tc(3),
                title="Flash Sale Cart Oversell on Concurrent Stock Depletion",
                description="Concurrent checkouts allowed stock overselling beyond available units.",
                category="transaction",
                sub_type="TXN-INV",
                severity="high",
                priority="high",
                affected_module="Inventory Service",
                steps_to_reproduce="15 simultaneous checkouts with stock of 10.",
                expected_result="10 succeed, 5 rejected as out-of-stock.",
                actual_result="12 completed orders.",
                assigned_to_id=dev_user.id,
                status="closed",
                retest_result="passed",
                phase_injected="Code",
                phase_detected="Production",
                is_production_leakage=1,
                root_cause="No reservation or concurrency control.",
                corrective_action="Fix the race condition and restore counts.",
                preventive_action="Reservation design review and concurrent-checkout load tests.",
                closed_at=utc_now() - timedelta(days=6)
            ),
            Defect(
                defect_code="DEF-01-007",
                project_id=project_id,
                requirement_id=req_id1,
                test_case_id=valid_tc(2),
                title="Stale Product Variant Pricing Display on Cached Catalog Pages",
                description="Catalog cache not invalidated on variant price updates.",
                category="data_integrity",
                sub_type="DAT-PROD",
                severity="medium",
                priority="medium",
                affected_module="Product Catalog Service",
                steps_to_reproduce="Update variant price and inspect public catalog.",
                expected_result="Updated price visible.",
                actual_result="Stale price shown from cache.",
                assigned_to_id=dev_user.id,
                status="closed",
                retest_result="passed",
                phase_injected="Design",
                phase_detected="Test",
                is_production_leakage=0,
                root_cause="Catalog sync desync or untyped product payload.",
                corrective_action="Correct catalog database entry and purge product cache.",
                preventive_action="Automated product feed schema validation and visual regression checks.",
                closed_at=utc_now() - timedelta(days=7)
            ),
            Defect(
                defect_code="DEF-01-008",
                project_id=project_id,
                requirement_id=req_id1,
                test_case_id=valid_tc(10),
                title="Missing Carrier Tracking Event Webhook Ingestion on Delayed Logistics Dispatch",
                description="Logistics carrier webhook dropped tracking update due to unhandled milestone payload.",
                category="functional",
                sub_type="DLV",
                severity="low",
                priority="low",
                affected_module="Logistics Integration Service",
                steps_to_reproduce="Receive carrier webhook with weather hold status.",
                expected_result="Tracking timeline updated.",
                actual_result="Webhook dropped.",
                assigned_to_id=dev_user.id,
                status="closed",
                retest_result="passed",
                phase_injected="Code",
                phase_detected="Test",
                is_production_leakage=0,
                root_cause="Courier webhook payload changes or unhandled delivery exception states.",
                corrective_action="Re-query carrier API and backfill tracking milestones.",
                preventive_action="Carrier integration contract tests and webhook dead-letter queues.",
                closed_at=utc_now() - timedelta(days=8)
            ),
            Defect(
                defect_code="DEF-01-009",
                project_id=project_id,
                requirement_id=req_id1,
                test_case_id=valid_tc(9),
                title="Inconsistent Tax Rounding Rule Specified in Checkout SRS Section 4.2",
                description="Requirement REQ-ECOM-004 omitted decimal precision rounding rule for multi-currency tax calculations.",
                category="requirements",
                sub_type="REQ",
                severity="high",
                priority="high",
                affected_module="Checkout Specification",
                steps_to_reproduce="Compare tax calculation in multi-currency cart against regional tax regulations.",
                expected_result="Tax rounding rule explicit to 2 decimal places using Banker's rounding.",
                actual_result="Rule unspecified, resulting in inconsistent developer implementation.",
                assigned_to_id=dev_user.id,
                status="closed",
                retest_result="passed",
                phase_injected="Requirements",
                phase_detected="Test",
                is_production_leakage=0,
                root_cause="Incomplete elicitation or checklist verification bypassed.",
                corrective_action="Revise requirement specification, baseline new SRS version, and re-review.",
                preventive_action="Strict 10-point requirements review checklist and automated clarity linter gating.",
                closed_at=utc_now() - timedelta(days=9)
            ),
            Defect(
                defect_code="DEF-01-010",
                project_id=project_id,
                requirement_id=req_id1,
                test_case_id=valid_tc(8),
                title="Payment Retry Button Disabled Without Visual Progress State on Mobile Viewport",
                description="When gateway retry is triggered on iOS Safari, the retry button freezes without showing a loading spinner.",
                category="usability",
                sub_type="UX",
                severity="medium",
                priority="medium",
                affected_module="Payment Form UI",
                steps_to_reproduce="Simulate transient payment failure on mobile viewport and tap Retry.",
                expected_result="Button displays disabled state with spinning indicator and countdown timer.",
                actual_result="Button is unresponsive without visual feedback, leading to user confusion.",
                assigned_to_id=dev_user.id,
                status="closed",
                retest_result="passed",
                phase_injected="Design",
                phase_detected="Test",
                is_production_leakage=0,
                root_cause="Missing UX prototype walkthrough and accessibility guideline non-conformance.",
                corrective_action="Redesign checkout step UI, update responsive CSS, and clarify CTA labels.",
                preventive_action="Customer prototype walkthrough and automated WCAG 2.1 accessibility linting.",
                closed_at=utc_now() - timedelta(days=10)
            )
        ])
        db.commit()

        # Update DEF-01-003 to sub_type SEC
        def3 = db.query(Defect).filter(Defect.defect_identifier == "DEF-01-003").first()
        if def3 and not def3.sub_type:
            def3.sub_type = "SEC"
            db.commit()

    # 15. Ensure Non-Conformances exist
    if db.query(NonConformance).count() == 0:
        db.add_all([
            NonConformance(
                nc_code="NC-01-001",
                qms_id=generate_qms_id(db, "ECOM", "NC"),
                legacy_id="NC-01-001",
                version=1,
                project_id=project_id,
                title="Peer Code Review Skipped for Hotfix Payment Patch",
                description="Emergency hotfix PR #104 was merged directly to main without mandatory two-person review sign-off.",
                deviation_type="review_skipped",
                severity="critical",
                status="open",
                identified_by_id=qm_user.id,
                assigned_to_id=dev_user.id,
                root_cause="Branch protection rule was bypassed using administrator privileges during production incident.",
                correction="Retroactively author code review CR-01-002 and execute full regression test suite.",
                corrective_action="Enforce strict CI branch protection blocking merges without signed peer review.",
                preventive_action="Automated pre-release gate check verifying 100% of merged commits have associated review records."
            ),
            NonConformance(
                nc_code="NC-01-002",
                qms_id=generate_qms_id(db, "ECOM", "NC"),
                legacy_id="NC-01-002",
                version=1,
                project_id=project_id,
                title="Design Baseline Checklist Incomplete Prior to Sprint 2 Code Freeze",
                description="Architecture design DR-01-001 was approved with 2 mandatory checklist items marked pending.",
                deviation_type="checklist_incomplete",
                severity="high",
                status="in_progress",
                identified_by_id=qm_user.id,
                assigned_to_id=dev_user.id,
                root_cause="Time pressure before sprint boundary resulted in deferred checklist evaluation.",
                correction="Reopen DR-01-001 and complete missing threat model and test hook evaluations.",
                corrective_action="Require all mandatory checklist items to be evaluated before baseline state transition is permitted.",
                preventive_action="Server-side state machine check blocking baseline approval on any unchecked mandatory checklist item."
            )
        ])
        db.commit()

    # 16. Ensure CAPA records exist (open, in_progress, closed)
    if db.query(CAPA).count() == 0:
        def1 = db.query(Defect).filter(Defect.defect_identifier == "DEF-01-001").first()
        def4 = db.query(Defect).filter(Defect.defect_identifier == "DEF-01-004").first()
        nc1 = db.query(NonConformance).filter(NonConformance.nc_code == "NC-01-001").first()

        db.add_all([
            CAPA(
                capa_code="CAPA-2026-01-001",
                qms_id=generate_qms_id(db, "ECOM", "CAPA"),
                legacy_id="CAPA-2026-01-001",
                version=1,
                project_id=project_id,
                defect_id=def1.id if def1 else None,
                title="Duplicate Payment Prevention via Redis Distributed Idempotency Key",
                root_cause_analysis="Stripe webhook callbacks lack unique transaction constraint and client lacked submit debounce.",
                rca_method="five_whys",
                rca_details=json.dumps({
                    "why1": "Why was the customer charged twice? Two identical webhook charge requests were processed concurrently.",
                    "why2": "Why were two processed? The webhook endpoint did not verify idempotency key uniqueness before capture.",
                    "why3": "Why was idempotency not checked? The payment controller lacked a distributed mutex lock.",
                    "why4": "Why was mutex lock missing? High-level design did not specify concurrent webhook race handling.",
                    "why5": "Root cause: Architecture review checklist lacked duplicate-submit and webhook-replay verification items."
                }),
                immediate_correction="Void duplicate authorization and credit customer card within 24 hours.",
                corrective_action="Add database unique constraint on (payment_provider, transaction_id) and implement Redis idempotency lock with 30s TTL.",
                preventive_action="Add duplicate-submit and webhook-replay cases to the design checklist and regression suite.",
                checklist_action=json.dumps({
                    "checklist_type": "design",
                    "action": "add_or_update",
                    "item_name": "Duplicate Payment & Webhook Replay Prevention",
                    "description": "Unique transaction idempotency keys, atomic webhook ingestion, and distributed locks preventing duplicate charge submission.",
                    "is_mandatory": True
                }),
                owner_id=dev_user.id,
                due_date=utc_now() + timedelta(days=14),
                status="open"
            ),
            CAPA(
                capa_code="CAPA-2026-01-002",
                qms_id=generate_qms_id(db, "ECOM", "CAPA"),
                legacy_id="CAPA-2026-01-002",
                version=1,
                project_id=project_id,
                non_conformance_id=nc1.id if nc1 else None,
                title="Mandatory Two-Person Code Review Gating and Separation of Duties",
                root_cause_analysis="Hotfix was pushed directly to production branch under incident pressure without review.",
                rca_method="fishbone",
                rca_details=json.dumps({
                    "people": "Developers bypassed process due to urgency during incident.",
                    "process": "No secondary approval required for hotfix branch bypass.",
                    "technology": "GitHub branch protection allowed administrator override.",
                    "measurement": "Release gate did not audit commit history against review records."
                }),
                immediate_correction="Post-review completed by Technical Architect and all findings triaged.",
                corrective_action="Deploy CI webhook blocking hotfix branch deployment without signed peer review record.",
                preventive_action="Release gate rule GATE-CODE fails if any commit in release lacks an approved peer review.",
                owner_id=dev_user.id,
                due_date=utc_now() + timedelta(days=7),
                status="in_progress"
            ),
            CAPA(
                capa_code="CAPA-2026-01-003",
                qms_id=generate_qms_id(db, "ECOM", "CAPA"),
                legacy_id="CAPA-2026-01-003",
                version=2,
                project_id=project_id,
                defect_id=def4.id if def4 else None,
                title="Daily Payment-to-Order Automated Reconciliation Engine",
                root_cause_analysis="Payment capture and order insertion were not atomic, causing orphaned charges during database connection timeouts.",
                rca_method="five_whys",
                rca_details=json.dumps({
                    "why1": "Why was payment debited with no order row? Database connection timed out after payment capture succeeded.",
                    "why2": "Why was the transaction not rolled back? Multi-system distributed transaction had no two-phase commit or compensation handler.",
                    "why3": "Why was no compensation triggered? Payment service threw uncaught timeout exception before queueing compensation message.",
                    "why4": "Why was exception uncaught? Timeout boundary was not wrapped in defensive try-except block.",
                    "why5": "Root cause: No daily reconciliation audit comparing Stripe settlement records against database orders."
                }),
                immediate_correction="Identified and backfilled 3 orphaned orders; issued formal customer status notification.",
                corrective_action="Implement two-phase atomic settlement with outbox pattern and daily automated reconciliation cron.",
                preventive_action="Daily payment-to-order reconciliation and an atomic-handling design checklist item.",
                checklist_action=json.dumps({
                    "checklist_type": "design",
                    "action": "add_or_update",
                    "item_name": "Daily Payment-to-Order Reconciliation Automation",
                    "description": "Daily automated reconciliation job between Stripe gateway settlement reports and internal order ledger.",
                    "is_mandatory": True
                }),
                owner_id=dev_user.id,
                due_date=utc_now() - timedelta(days=10),
                status="closed",
                verification_evidence="Verified 14 days of automated daily reconciliation reports with 0 unmatched transactions.",
                effectiveness_review="Post-implementation analysis showed 100% match rate across 45,000 transactions with zero orphaned charges.",
                is_effective=True,
                closed_at=utc_now() - timedelta(days=5)
            )
        ])
        db.commit()

        # Seed initial GovernanceChecklist version
        db.add(GovernanceChecklist(
            checklist_type="design",
            version=1,
            name="Architecture & Design Baseline Checklist v1",
            description="Initial baselined architecture checklist.",
            items_json=json.dumps([{"id": item[0], "name": item[1], "description": item[2], "is_mandatory": item[3]} for item in DEFAULT_DESIGN_CHECKLIST]),
            is_active=True,
            created_from_capa_id=None,
            created_by_id=qm_user.id
        ))
        db.commit()

    # 17. Ensure test cases have test_type and module
    tcs = db.query(TestCase).all()
    test_type_map = {
        1: ("unit", "cart"),
        2: ("unit", "cart"),
        3: ("functional", "order"),
        4: ("payment_sandbox", "payment"),
        5: ("payment_sandbox", "payment"),
        6: ("payment_sandbox", "payment"),
        7: ("payment_sandbox", "payment"),
        8: ("staging_checkout_run", "checkout"),
        9: ("regression", "order"),
        10: ("uat", "delivery")
    }
    for tc in tcs:
        t_info = test_type_map.get(tc.id, ("functional", "payment"))
        tc.test_type = t_info[0]
        tc.affected_module = t_info[1]
        if tc.test_type == "staging_checkout_run":
            tc.p95_latency_ms = 850
            tc.success_rate_pct = 99
    db.commit()

    print("  [+] Seeded comprehensive RDM demo dataset (3 providers, 20 requirements, conflict log, baseline, CRs, RTM).")


def migrate_qms_unique_ids(db: Session):
    """
    Migrates existing records to canonical sequential QMS IDs (<ORG>-<PROJECT>-<TYPE>-<NNNN>),
    stores original identifiers into legacy_id, and synchronizes the id_counters table.
    """
    from app.core.id_generation import (
        ensure_counter_table,
        generate_qms_id,
        is_canonical_qms_id,
    )

    ensure_counter_table(db)

    # 1. Requirements (REQ)
    reqs = db.query(Requirement).order_by(Requirement.id.asc()).all()
    for r in reqs:
        if not getattr(r, "legacy_id", None):
            r.legacy_id = r.requirement_code
        if not getattr(r, "qms_id", None) or not is_canonical_qms_id(r.qms_id):
            r.qms_id = generate_qms_id(db, "ECOM", "REQ")

    # 2. Defects (DEF)
    defs = db.query(Defect).order_by(Defect.id.asc()).all()
    for d in defs:
        if not getattr(d, "legacy_id", None):
            d.legacy_id = d.defect_identifier
        if not getattr(d, "qms_id", None) or not is_canonical_qms_id(d.qms_id):
            d.qms_id = generate_qms_id(db, "ECOM", "DEF")

    # 3. Reviews (DES / RVW)
    revs = db.query(Review).order_by(Review.id.asc()).all()
    for rv in revs:
        if not getattr(rv, "legacy_id", None):
            rv.legacy_id = rv.review_code
        if not getattr(rv, "qms_id", None) or not is_canonical_qms_id(rv.qms_id):
            t_code = "DES" if rv.review_type == "design" else "CODE"
            rv.qms_id = generate_qms_id(db, "ECOM", t_code)

    # 4. Tasks (CODE)
    tasks = db.query(DevTask).order_by(DevTask.id.asc()).all()
    for t in tasks:
        if not getattr(t, "legacy_id", None):
            t.legacy_id = t.task_code
        if not getattr(t, "qms_id", None) or not is_canonical_qms_id(t.qms_id):
            t.qms_id = generate_qms_id(db, "ECOM", "CODE")

    # 5. Tests (TST)
    tcs = db.query(TestCase).order_by(TestCase.id.asc()).all()
    for tc in tcs:
        if not getattr(tc, "legacy_id", None):
            tc.legacy_id = tc.tc_code
        if not getattr(tc, "qms_id", None) or not is_canonical_qms_id(tc.qms_id):
            tc.qms_id = generate_qms_id(db, "ECOM", "TST")

    # 6. CAPA (CAPA)
    capas = db.query(CAPA).order_by(CAPA.id.asc()).all()
    for c in capas:
        if not getattr(c, "legacy_id", None):
            c.legacy_id = c.capa_code
        if not getattr(c, "qms_id", None) or not is_canonical_qms_id(c.qms_id):
            c.qms_id = generate_qms_id(db, "ECOM", "CAPA")

    # 7. Releases (MIL)
    rels = db.query(Release).order_by(Release.id.asc()).all()
    for rel in rels:
        if not getattr(rel, "legacy_id", None):
            rel.legacy_id = rel.release_identifier
        if not getattr(rel, "qms_id", None) or not is_canonical_qms_id(rel.qms_id):
            rel.qms_id = generate_qms_id(db, "ECOM", "MIL")

    # 8. Audit Logs (AUD)
    auds = db.query(AuditLog).order_by(AuditLog.id.asc()).all()
    for a in auds:
        if not getattr(a, "qms_id", None) or not is_canonical_qms_id(a.qms_id):
            a.qms_id = generate_qms_id(db, "ECOM", "AUD")

    # 9. Quality Objectives (OBJ)
    objs = db.query(QualityObjective).order_by(QualityObjective.id.asc()).all()
    for o in objs:
        if not getattr(o, "qms_id", None) or not is_canonical_qms_id(o.qms_id):
            o.qms_id = generate_qms_id(db, "ECOM", "OBJ")

    # 10. Quality Assurance Plans (PLN)
    plans = db.query(QualityAssurancePlan).order_by(QualityAssurancePlan.id.asc()).all()
    for p in plans:
        if not getattr(p, "qms_id", None) or not is_canonical_qms_id(p.qms_id):
            p.qms_id = generate_qms_id(db, "ECOM", "PLN")

    # 11. Requirement Providers (PRV)
    from app.models.rdm import (
        RequirementProvider, CustomerArtifactReviewLog, ElicitationPlan,
        ElicitationSession, ConflictLog, AssumptionRisk, PrototypeRecord,
        SRSBaseline, ChangeRequest
    )
    prvs = db.query(RequirementProvider).order_by(RequirementProvider.id.asc()).all()
    for prov in prvs:
        if not getattr(prov, "legacy_id", None):
            prov.legacy_id = f"PRV-{prov.id:03d}"
        if not getattr(prov, "qms_id", None) or not is_canonical_qms_id(prov.qms_id):
            prov.qms_id = generate_qms_id(db, "ECOM", "PRV")

    # 12. Customer Artifact Reviews (ELI)
    arts = db.query(CustomerArtifactReviewLog).order_by(CustomerArtifactReviewLog.id.asc()).all()
    for art in arts:
        if not getattr(art, "legacy_id", None):
            art.legacy_id = f"ART-{art.id:03d}"
        if not getattr(art, "qms_id", None) or not is_canonical_qms_id(art.qms_id):
            art.qms_id = generate_qms_id(db, "ECOM", "ELI")

    # 13. Elicitation Plans (ELI)
    eplans = db.query(ElicitationPlan).order_by(ElicitationPlan.id.asc()).all()
    for ep in eplans:
        if not getattr(ep, "legacy_id", None):
            ep.legacy_id = f"PLAN-{ep.id:03d}"
        if not getattr(ep, "qms_id", None) or not is_canonical_qms_id(ep.qms_id):
            ep.qms_id = generate_qms_id(db, "ECOM", "ELI")

    # 14. Elicitation Sessions (ELI)
    esess = db.query(ElicitationSession).order_by(ElicitationSession.id.asc()).all()
    for es in esess:
        if not getattr(es, "legacy_id", None):
            es.legacy_id = es.session_code or f"SES-{es.id:03d}"
        if not getattr(es, "qms_id", None) or not is_canonical_qms_id(es.qms_id):
            es.qms_id = generate_qms_id(db, "ECOM", "ELI")

    # 15. Conflict Logs (FND)
    clogs = db.query(ConflictLog).order_by(ConflictLog.id.asc()).all()
    for cl in clogs:
        if not getattr(cl, "legacy_id", None):
            cl.legacy_id = f"CONF-{cl.id:03d}"
        if not getattr(cl, "qms_id", None) or not is_canonical_qms_id(cl.qms_id):
            cl.qms_id = generate_qms_id(db, "ECOM", "FND")

    # 16. Assumptions & Risks (ELI)
    ar_recs = db.query(AssumptionRisk).order_by(AssumptionRisk.id.asc()).all()
    for ar in ar_recs:
        if not getattr(ar, "legacy_id", None):
            ar.legacy_id = f"{ar.record_type[:3].upper()}-{ar.id:03d}"
        if not getattr(ar, "qms_id", None) or not is_canonical_qms_id(ar.qms_id):
            ar.qms_id = generate_qms_id(db, "ECOM", "ELI")

    # 17. Prototypes (ELI)
    protos = db.query(PrototypeRecord).order_by(PrototypeRecord.id.asc()).all()
    for pr in protos:
        if not getattr(pr, "legacy_id", None):
            pr.legacy_id = f"PROTO-{pr.id:03d}"
        if not getattr(pr, "qms_id", None) or not is_canonical_qms_id(pr.qms_id):
            pr.qms_id = generate_qms_id(db, "ECOM", "ELI")

    # 18. SRS Baselines (BSL)
    srs_b = db.query(SRSBaseline).order_by(SRSBaseline.id.asc()).all()
    for sb in srs_b:
        if not getattr(sb, "legacy_id", None):
            sb.legacy_id = f"BSL-{sb.id:03d}"
        if not getattr(sb, "qms_id", None) or not is_canonical_qms_id(sb.qms_id):
            sb.qms_id = generate_qms_id(db, "ECOM", "BSL")

    # 19. Change Requests (CR)
    crs = db.query(ChangeRequest).order_by(ChangeRequest.id.asc()).all()
    for cr in crs:
        if not getattr(cr, "legacy_id", None):
            cr.legacy_id = cr.cr_code or f"CR-{cr.id:03d}"
        if not getattr(cr, "qms_id", None) or not is_canonical_qms_id(cr.qms_id):
            cr.qms_id = generate_qms_id(db, "ECOM", "CR")

    # 20. Non-Conformances (NC)
    ncs = db.query(NonConformance).order_by(NonConformance.id.asc()).all()
    for nc in ncs:
        if not getattr(nc, "legacy_id", None):
            nc.legacy_id = nc.nc_code or f"NC-{nc.id:03d}"
        if not getattr(nc, "qms_id", None) or not is_canonical_qms_id(nc.qms_id):
            nc.qms_id = generate_qms_id(db, "ECOM", "NC")

    # 21. Milestone Reviews (REV)
    from app.models.rdm import MilestoneReview
    mrs = db.query(MilestoneReview).order_by(MilestoneReview.id.asc()).all()
    for mr in mrs:
        if not getattr(mr, "qms_id", None) or not is_canonical_qms_id(mr.qms_id):
            mr.qms_id = generate_qms_id(db, "ECOM", "REV")

    db.commit()


def migrate_audit_hash_chain(db: Session, bind_engine=None):
    """
    Backfills prev_hash and entry_hash for existing audit logs that do not yet have an entry_hash.
    """
    from app.services.audit import GENESIS_HASH, compute_canonical_json, compute_entry_hash
    unhashed_count = db.query(AuditLog).filter((AuditLog.entry_hash == None) | (AuditLog.entry_hash == "")).count()
    if unhashed_count == 0:
        return

    # Temporarily drop trigger to allow backfilling legacy records
    from sqlalchemy import text
    eng = bind_engine or (db.bind if (db and db.bind) else engine)
    with eng.connect() as conn:
        if "sqlite" in str(eng.url):
            try:
                conn.execute(text("DROP TRIGGER IF EXISTS trg_audit_logs_no_update;"))
                conn.commit()
            except Exception:
                pass

    entries = db.query(AuditLog).order_by(AuditLog.id.asc()).all()
    if not entries:
        return

    expected_prev = GENESIS_HASH
    for item in entries:
        ts_str = item.timestamp.isoformat() if hasattr(item.timestamp, "isoformat") else str(item.timestamp)
        canonical_json = compute_canonical_json(
            qms_id=item.qms_id,
            actor=item.username,
            role=item.role or "SYSTEM",
            action=item.action,
            entity=item.entity_type,
            entity_id=item.entity_id,
            before_after_summary=item.change_details,
            timestamp_iso=ts_str,
        )
        calculated_hash = compute_entry_hash(expected_prev, canonical_json)
        if item.prev_hash != expected_prev or item.entry_hash != calculated_hash:
            item.prev_hash = expected_prev
            item.entry_hash = calculated_hash
        expected_prev = item.entry_hash

    db.commit()


def ensure_audit_triggers(bind_engine=None):
    """
    Creates SQLite BEFORE UPDATE and BEFORE DELETE triggers on audit_logs
    to enforce append-only immutability at the database level.
    """
    from sqlalchemy import text
    eng = bind_engine or engine
    with eng.connect() as conn:
        if "sqlite" in str(eng.url):
            try:
                conn.execute(text("""
                    CREATE TRIGGER IF NOT EXISTS trg_audit_logs_no_update
                    BEFORE UPDATE ON audit_logs
                    BEGIN
                        SELECT RAISE(ABORT, 'Audit log entries are immutable and append-only.');
                    END;
                """))
                conn.execute(text("""
                    CREATE TRIGGER IF NOT EXISTS trg_audit_logs_no_delete
                    BEFORE DELETE ON audit_logs
                    BEGIN
                        SELECT RAISE(ABORT, 'Audit log entries cannot be deleted.');
                    END;
                """))
                conn.commit()
            except Exception:
                pass


def sync_inbox_demo_state(db: Session):
    """
    Ensures baseline demonstration records have realistic pending workflow states
    for the Next Best Action inbox (e.g. unsigned checklists for BA, resolved defect for QA).
    """
    from app.models.rdm import RDMChecklistItem, ImpactEstimation
    from app.models.defect import Defect

    # 1. Ensure exactly 3 unsigned checklist items for BA Team
    chk_items = db.query(RDMChecklistItem).order_by(RDMChecklistItem.id.asc()).all()
    if len(chk_items) >= 3:
        for item in chk_items[-3:]:
            item.signed_at = None
            item.signed_by_name = None
            item.signed_by_role = None
            item.signed_by_user_id = None

    # 2. Ensure a resolved defect exists for QA Lead re-test
    d2 = db.query(Defect).filter(Defect.defect_code == "DEF-01-002").first()
    if d2 and d2.status != "resolved":
        d2.status = "resolved"
        d2.retest_result = "Pending"

    # 3. Ensure a submitted impact estimation exists for CEO approval
    est2 = db.query(ImpactEstimation).filter(ImpactEstimation.id == 2).first()
    if est2 and est2.status != "submitted":
        est2.status = "submitted"

    db.commit()


def seed_phase4_procedure_and_estimation_data(db: Session):
    """
    Seeds Phase 4 Review Procedure and Estimation data:
    1. Stage C Documents: Technical Architecture Document, Design Document, Test Plan.
    2. Completed requirement review with 8 findings (one Major finding still open to show blocking rule).
    3. Estimation with an impact conflict, three-point PERT math, and CEO approval.
    """
    wf = db.query(RDMWorkflow).first()
    if not wf:
        return

    admin_user = db.query(User).filter(User.username == "admin").first()
    qm_user = db.query(User).filter(User.username == "qamanager").first() or admin_user
    dev_user = db.query(User).filter(User.username == "developer").first() or admin_user
    tester_user = db.query(User).filter(User.username == "tester").first() or admin_user
    reviewer_user = db.query(User).filter(User.username == "reviewer").first() or admin_user

    # 1. Stage C Engineering Documents
    doc1 = db.query(StageCDocument).filter(StageCDocument.rdm_workflow_id == wf.id, StageCDocument.doc_type == "tech_arch_doc").first()
    if not doc1:
        db.add(StageCDocument(
            qms_id="AMS-ECOM-DES-0010",
            rdm_workflow_id=wf.id,
            doc_type="tech_arch_doc",
            title="ShopAssure Core Microservices & Event Architecture Specification",
            version_label="v1.0",
            owner_name="Marcus Vance (Technical Architect)",
            owner_role="Technical Architect",
            link_or_ref="https://wiki.shopassure.internal/arch/core-v1.0",
            attached_by_id=reviewer_user.id,
            attached_by_name="Marcus Vance (Technical Architect)",
            attached_at=utc_now() - timedelta(days=12),
        ))

    doc2 = db.query(StageCDocument).filter(StageCDocument.rdm_workflow_id == wf.id, StageCDocument.doc_type == "design_doc").first()
    if not doc2:
        db.add(StageCDocument(
            qms_id="AMS-ECOM-DES-0011",
            rdm_workflow_id=wf.id,
            doc_type="design_doc",
            title="Checkout & Payment Webhook Idempotency High-Level Design",
            version_label="v1.2",
            owner_name="Marcus Vance (Technical Architect)",
            owner_role="Technical Architect",
            link_or_ref="https://wiki.shopassure.internal/design/checkout-v1.2",
            attached_by_id=reviewer_user.id,
            attached_by_name="Marcus Vance (Technical Architect)",
            attached_at=utc_now() - timedelta(days=11),
        ))

    doc3 = db.query(StageCDocument).filter(StageCDocument.rdm_workflow_id == wf.id, StageCDocument.doc_type == "test_plan").first()
    if not doc3:
        db.add(StageCDocument(
            qms_id="AMS-ECOM-TST-0010",
            rdm_workflow_id=wf.id,
            doc_type="test_plan",
            title="ShopAssure Master Test Plan & Release Gate Strategy",
            version_label="v1.0",
            owner_name="Elena Rostova (Test Manager)",
            owner_role="Test Manager",
            link_or_ref="https://wiki.shopassure.internal/qa/master-test-plan-v1.0",
            attached_by_id=tester_user.id,
            attached_by_name="Elena Rostova (Test Manager)",
            attached_at=utc_now() - timedelta(days=10),
        ))
    db.commit()

    # 2. Formal Requirement Review with 8 Findings (1 Major finding still open to demonstrate blocking rule)
    req_rev = db.query(Review).filter(Review.review_code == "RVW-REQ-001").first()
    if not req_rev:
        req_rev = Review(
            qms_id="AMS-ECOM-RVW-0001",
            review_code="RVW-REQ-001",
            project_id=wf.project_id,
            review_type="requirement",
            artifact_type="requirement",
            artifact_id="AMS-ECOM-BSL-0001",
            artifact_version="v1.0",
            title="Formal SRS Requirements Inspection & Validation Review",
            target_ref="SRS Baseline v1.0",
            author_id=dev_user.id,
            author_name="Priya Sharma (Lead BA)",
            moderator_id=qm_user.id,
            moderator_name="Sarah Jenkins (Quality Manager)",
            reviewers_list=json.dumps(["Marcus Vance (Technical Architect)", "Elena Rostova (Test Manager)", "Sarah Jenkins (Project Manager)"]),
            planned_date=utc_now() - timedelta(days=14),
            actual_date=utc_now() - timedelta(days=13),
            entry_criteria_checked=True,
            entry_criteria_notes="All 22 requirements drafted, lint clarity >= 80, acceptance criteria populated.",
            status="in_progress",
            decision="Re-review required",
            exit_criteria="Zero open Major findings, 100% findings verified or closed.",
            exit_criteria_met=False,
            rework_owner="Priya Sharma (Lead BA)",
            rework_due_date=utc_now() + timedelta(days=3),
            is_closed=False,
            is_baselined=False,
            created_at=utc_now() - timedelta(days=14),
        )
        db.add(req_rev)
        db.commit()
        db.refresh(req_rev)

    # Populate 8 findings for req_rev
    findings_seed = [
        ("AMS-ECOM-FND-0001", "REQ-ECOM-001 Statement", "Missing idempotent transaction retry specification for 3D-Secure payment timeouts", "Major", "omission", "Priya Sharma", "Open", dev_user.id, None, None, None),
        ("AMS-ECOM-FND-0002", "REQ-ECOM-004 / REQ-ECOM-022", "Cart discount calculation contradicted coupon limit policy", "Major", "conflict", "Priya Sharma", "Verified", dev_user.id, reviewer_user.id, utc_now() - timedelta(days=10), "Resolved in REQ-ECOM-022 single coupon precedence rules."),
        ("AMS-ECOM-FND-0003", "REQ-ECOM-005 Acceptance Criteria", "Term 'quick response' undefined in search filter specification", "Minor", "ambiguity", "Priya Sharma", "Verified", dev_user.id, reviewer_user.id, utc_now() - timedelta(days=10), "Quantified to p95 < 200ms in updated AC."),
        ("AMS-ECOM-FND-0004", "REQ-ECOM-007 AC #3", "Acceptance criteria 3 lacked quantitative boundary threshold", "Minor", "not testable", "Priya Sharma", "Closed", dev_user.id, tester_user.id, utc_now() - timedelta(days=9), "Clamped price to $0.01 floor with boundary test case TC-ECOM-008."),
        ("AMS-ECOM-FND-0005", "Section 2.4", "Heading hierarchy in section 2.4 did not follow ISO/IEC/IEEE 29148 standard template", "Observation", "standard violation", "Priya Sharma", "Closed", dev_user.id, qm_user.id, utc_now() - timedelta(days=9), "Realigned section numbering with standard template."),
        ("AMS-ECOM-FND-0006", "REQ-ECOM-012", "Tax rounding rule lacked cross-reference to statutory financial specification", "Minor", "not traceable", "Priya Sharma", "Verified", dev_user.id, reviewer_user.id, utc_now() - timedelta(days=8), "Added statutory citation to IRS Pub 15 and EU VAT Directive."),
        ("AMS-ECOM-FND-0007", "REQ-ECOM-006 Flow 2a", "Clarified webhook retry backoff policy to exponential with jitter", "Observation", "ambiguity", "Priya Sharma", "Closed", dev_user.id, qm_user.id, utc_now() - timedelta(days=8), "Detailed retry schedule (1s, 2s, 4s, 8s, 16s + jitter) added."),
        ("AMS-ECOM-FND-0008", "REQ-ECOM-015", "Missing international address postal code format validation regex for UK/Canada", "Minor", "omission", "Priya Sharma", "Verified", dev_user.id, tester_user.id, utc_now() - timedelta(days=7), "Added alphanumeric postal code validation pattern."),
    ]

    for (f_qms_id, loc, desc, sev, cat, owner, stat, cb_id, vb_id, va_at, v_notes) in findings_seed:
        existing_fnd = db.query(ReviewFinding).filter(ReviewFinding.qms_id == f_qms_id).first()
        if not existing_fnd:
            db.add(ReviewFinding(
                qms_id=f_qms_id,
                review_id=req_rev.id,
                location=loc,
                description=desc,
                severity=sev,
                category=cat,
                owner=owner,
                status=stat,
                created_by_id=cb_id,
                verified_by_id=vb_id,
                verified_at=va_at,
                verification_notes=v_notes,
                closed_at=va_at if stat == "Closed" else None,
                created_at=utc_now() - timedelta(days=13),
            ))
    db.commit()

    # 3. Accepted Requirement Review for Baseline validation
    acc_rev = db.query(Review).filter(Review.review_code == "RVW-REQ-000").first()
    if not acc_rev:
        acc_rev = Review(
            qms_id="AMS-ECOM-RVW-0000",
            review_code="RVW-REQ-000",
            project_id=wf.project_id,
            review_type="requirement",
            artifact_type="requirement",
            artifact_id="AMS-ECOM-BSL-0001",
            artifact_version="v1.0",
            title="Accepted Formal SRS Requirements Baseline Review",
            target_ref="SRS Baseline v1.0",
            author_id=dev_user.id,
            author_name="Priya Sharma (Lead BA)",
            moderator_id=qm_user.id,
            moderator_name="Sarah Jenkins (Quality Manager)",
            reviewers_list=json.dumps(["Marcus Vance (Technical Architect)", "Elena Rostova (Test Manager)"]),
            planned_date=utc_now() - timedelta(days=11),
            actual_date=utc_now() - timedelta(days=10),
            status="passed",
            decision="Accepted",
            is_closed=True,
            is_baselined=True,
            created_at=utc_now() - timedelta(days=11),
        )
        db.add(acc_rev)
        db.commit()

    # 4. Estimation with an impact conflict, three-point PERT math, Monte Carlo simulation, and CEO approval
    est1 = db.query(ImpactEstimation).filter(ImpactEstimation.qms_id == "AMS-ECOM-EST-0001").first()
    if not est1:
        from app.core.monte_carlo import run_monte_carlo_simulation
        sim_res = run_monte_carlo_simulation(
            optimistic_effort=28.0,
            most_likely_effort=38.0,
            pessimistic_effort=60.0,
            schedule_weeks=8.0,
            seed=42,
            method="beta-pert",
            runs=10000
        )

        est1 = ImpactEstimation(
            qms_id="AMS-ECOM-EST-0001",
            estimation_code="EST-ECOM-01-01",
            rdm_workflow_id=wf.id,
            requirement_set_id="REQ-SET-2026-REL1",
            method="three-point",
            assumptions="Based on 5 backend engineers, 3 frontend engineers, 2 QA specialists over 4 sprint cycles with 15% contingency for third-party payment gateway sandbox validation.",
            requirements_effort=4.0,
            design_effort=6.0,
            development_effort=16.0,
            testing_effort=8.0,
            review_effort=3.0,
            management_effort=3.0,
            optimistic_effort=28.0,
            most_likely_effort=38.0,
            pessimistic_effort=60.0,
            expected_effort=40.0,
            contingency_percent=15.0,
            contingency_days=6.0,
            total_effort=46.0,
            effort_days=46.0,
            schedule_weeks=8.0,
            cost_impact=45000.0,
            resources_allocated=json.dumps({"Backend Developers": 5, "Frontend Developers": 3, "QA Engineers": 2, "Technical Architect": 0.5, "Project Manager": 0.5}),
            conflict_flag=True,
            conflicts_with_projects="Staging test cluster lock conflict with B2B loyalty points release during sprint 4.",
            mitigation="Deploy dedicated isolated ephemeral cluster namespace and schedule B2B regression suite during off-peak window (01:00-05:00 UTC).",
            simulation_seed=42,
            simulation_method="beta-pert",
            simulation_runs=10000,
            simulation_p50_effort=sim_res["effort"]["p50"],
            simulation_p80_effort=sim_res["effort"]["p80"],
            simulation_p90_effort=sim_res["effort"]["p90"],
            simulation_p50_schedule=sim_res["schedule"]["p50"],
            simulation_p80_schedule=sim_res["schedule"]["p80"],
            simulation_p90_schedule=sim_res["schedule"]["p90"],
            simulation_results=json.dumps(sim_res),
            status="approved",
            ceo_decision="Approved",
            ceo_comments="Approved under condition that ephemeral cluster isolation is verified before week 6.",
            approved_by_id=admin_user.id,
            approved_at=utc_now() - timedelta(days=8),
            revised_plan_data=json.dumps([
                {"milestone": "Requirements Freeze & Review Gate", "target_date": (utc_now() - timedelta(days=7)).strftime("%Y-%m-%d"), "owner": "Priya Sharma (Lead BA)", "status": "completed"},
                {"milestone": "Architecture & Microservices Baseline", "target_date": (utc_now() + timedelta(days=5)).strftime("%Y-%m-%d"), "owner": "Marcus Vance (Technical Architect)", "status": "committed"},
                {"milestone": "Core E-Commerce Sprint Execution", "target_date": (utc_now() + timedelta(days=25)).strftime("%Y-%m-%d"), "owner": "Sarah Jenkins (Project Manager)", "status": "committed"},
                {"milestone": "UAT & Master Release Gate Verification", "target_date": (utc_now() + timedelta(days=40)).strftime("%Y-%m-%d"), "owner": "Elena Rostova (Test Manager)", "status": "committed"},
            ]),
            revised_plan_ref="Revised Plan for AMS-ECOM-EST-0001 (Approved)",
            actual_effort=43.5,
            actual_cost=42000.0,
            actual_schedule_weeks=7.5,
            variance_percent=-5.43,
            variance_explanation="Completed 2.5 days under contingency allowance due to high test automation reusability.",
            variance_updated_at=utc_now() - timedelta(days=1),
            version=1,
            is_current=True,
        )
        db.add(est1)
        db.commit()


def init_db(drop_all: bool = False, session: Session = None, clean_mode: bool = False):
    """Initializes the database schema and seeds initial data."""
    target_engine = session.bind if (session and session.bind) else engine
    if drop_all:
        print("[!] Resetting database schema (dropping all tables)...")
        from sqlalchemy import text
        with target_engine.connect() as conn:
            if "sqlite" in str(target_engine.url):
                conn.execute(text("PRAGMA foreign_keys = OFF;"))
                conn.commit()
            for table_name in [
                "document_versions", "documents",
                "release_gate_results", "releases", "capa",
                "defect_history", "defects", "test_executions", "test_cases",
                "review_checklist_items", "dev_tasks", "reviews",
                "requirement_versions", "requirements",
                "risk_assessments", "quality_metrics", "quality_objectives",
                "quality_assurance_plans", "project_milestones",
                "audit_logs", "projects", "users"
            ]:
                conn.execute(text(f"DROP TABLE IF EXISTS {table_name};"))
            conn.commit()
            if "sqlite" in str(target_engine.url):
                conn.execute(text("PRAGMA foreign_keys = ON;"))
                conn.commit()

    print("[*] Creating database tables if not existing...")
    Base.metadata.create_all(bind=target_engine)

    # Automatic schema migration for new columns in SQLite
    from sqlalchemy import text
    with target_engine.connect() as conn:
        for tbl, col, col_type in [
            ("requirement_providers", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("assumption_risks", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("analysis_flags", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("srs_baselines", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("elicitation_plans", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("conflict_logs", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("prototype_records", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("rdm_checklist_items", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("impact_estimations", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("change_requests", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("milestone_reviews", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("milestone_reviews", "qms_id", "VARCHAR(100)"),
            ("milestone_reviews", "entry_criteria_checked", "BOOLEAN DEFAULT 1"),
            ("milestone_reviews", "pm_signature", "VARCHAR(255)"),
            ("milestone_reviews", "gaps_with_owners", "TEXT"),
            ("defects", "sub_type", "VARCHAR(50)"),
            ("defects", "phase_injected", "VARCHAR(50) DEFAULT 'Code'"),
            ("defects", "phase_detected", "VARCHAR(50) DEFAULT 'Test'"),
            ("defects", "review_missed_id", "INTEGER"),
            ("defects", "qms_id", "VARCHAR(100)"),
            ("defects", "legacy_id", "VARCHAR(100)"),
            ("defects", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("requirements", "qms_id", "VARCHAR(100)"),
            ("requirements", "legacy_id", "VARCHAR(100)"),
            ("reviews", "qms_id", "VARCHAR(100)"),
            ("reviews", "legacy_id", "VARCHAR(100)"),
            ("reviews", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("dev_tasks", "qms_id", "VARCHAR(100)"),
            ("dev_tasks", "legacy_id", "VARCHAR(100)"),
            ("dev_tasks", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("test_cases", "qms_id", "VARCHAR(100)"),
            ("test_cases", "legacy_id", "VARCHAR(100)"),
            ("test_cases", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("test_cases", "test_type", "VARCHAR(50) DEFAULT 'functional'"),
            ("test_cases", "affected_module", "VARCHAR(100) DEFAULT 'payment'"),
            ("test_cases", "p95_latency_ms", "INTEGER"),
            ("test_cases", "success_rate_pct", "INTEGER"),
            ("capas", "qms_id", "VARCHAR(100)"),
            ("capas", "legacy_id", "VARCHAR(100)"),
            ("capas", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("capas", "non_conformance_id", "INTEGER"),
            ("capas", "rca_method", "VARCHAR(50) DEFAULT 'five_whys'"),
            ("capas", "rca_details", "TEXT"),
            ("capas", "checklist_action", "TEXT"),
            ("non_conformances", "qms_id", "VARCHAR(100)"),
            ("non_conformances", "legacy_id", "VARCHAR(100)"),
            ("non_conformances", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("releases", "qms_id", "VARCHAR(100)"),
            ("releases", "legacy_id", "VARCHAR(100)"),
            ("audit_logs", "qms_id", "VARCHAR(100)"),
            ("audit_logs", "role", "VARCHAR(100) DEFAULT 'Quality Manager'"),
            ("audit_logs", "legacy_id", "VARCHAR(100)"),
            ("audit_logs", "prev_hash", "VARCHAR(64) DEFAULT '0000000000000000000000000000000000000000000000000000000000000000'"),
            ("audit_logs", "entry_hash", "VARCHAR(64)"),
            ("srs_baselines", "qms_id", "VARCHAR(100)"),
            ("srs_baselines", "legacy_id", "VARCHAR(100)"),
            ("change_requests", "qms_id", "VARCHAR(100)"),
            ("change_requests", "legacy_id", "VARCHAR(100)"),
            ("quality_objectives", "qms_id", "VARCHAR(100)"),
            ("quality_objectives", "legacy_id", "VARCHAR(100)"),
            ("quality_objectives", "version", "INTEGER DEFAULT 1 NOT NULL"),
            ("quality_objectives", "measure", "VARCHAR(255)"),
            ("quality_objectives", "data_source", "VARCHAR(255)"),
            ("quality_objectives", "problem_addressed", "VARCHAR(255)"),
            ("quality_objectives", "responsible_owner", "VARCHAR(100)"),
            ("quality_assurance_plans", "qms_id", "VARCHAR(100)"),
            ("quality_assurance_plans", "status", "VARCHAR(50) DEFAULT 'approved'"),
            ("quality_assurance_plans", "approved_by_id", "INTEGER"),
            ("quality_assurance_plans", "approved_by_name", "VARCHAR(100)"),
            ("quality_assurance_plans", "approved_at", "DATETIME"),
            ("quality_assurance_plans", "objectives_summary", "TEXT"),
            ("quality_assurance_plans", "selected_factors", "TEXT"),
            ("quality_assurance_plans", "planned_reviews_tests", "TEXT"),
            ("quality_assurance_plans", "metrics_and_targets", "TEXT"),
            ("quality_assurance_plans", "release_gate_criteria", "TEXT"),
            ("quality_assurance_plans", "owners", "TEXT"),
            ("quality_assurance_plans", "revision_notes", "TEXT"),
            ("quality_assurance_plans", "previous_version_id", "INTEGER"),
            ("quality_assurance_plans", "updated_at", "DATETIME"),
            # RDM Stage A/B Enhancements
            ("rdm_workflows", "acceptance_criteria_status", "VARCHAR(50) DEFAULT 'draft'"),
            ("rdm_workflows", "acceptance_criteria_approved_by_id", "INTEGER"),
            ("rdm_workflows", "acceptance_criteria_approved_at", "DATETIME"),
            ("requirement_providers", "qms_id", "VARCHAR(100)"),
            ("requirement_providers", "legacy_id", "VARCHAR(100)"),
            ("requirement_providers", "role", "VARCHAR(255)"),
            ("requirement_providers", "location", "VARCHAR(100) DEFAULT 'customer site'"),
            ("requirement_providers", "availability", "VARCHAR(255)"),
            ("requirement_providers", "is_mandatory", "BOOLEAN DEFAULT 1"),
            ("elicitation_plans", "qms_id", "VARCHAR(100)"),
            ("elicitation_plans", "location", "VARCHAR(100) DEFAULT 'remote'"),
            ("elicitation_plans", "participants", "TEXT"),
            ("elicitation_plans", "objective", "TEXT"),
            ("elicitation_plans", "status", "VARCHAR(50) DEFAULT 'planned'"),
            ("conflict_logs", "qms_id", "VARCHAR(100)"),
            ("conflict_logs", "decided_by_name", "VARCHAR(255)"),
            ("assumption_risks", "qms_id", "VARCHAR(100)"),
            ("assumption_risks", "communicated_by_id", "INTEGER"),
            ("assumption_risks", "communicated_by_name", "VARCHAR(255)"),
            ("assumption_risks", "communicated_to_provider_id", "INTEGER"),
            ("assumption_risks", "communicated_to_provider_name", "VARCHAR(255)"),
            ("assumption_risks", "acknowledged_at", "DATETIME"),
            ("prototype_records", "qms_id", "VARCHAR(100)"),
            ("prototype_records", "linked_requirements", "TEXT"),
            ("prototype_records", "rejection_open_item", "TEXT"),
            ("rdm_checklist_items", "comments", "TEXT"),
            ("srs_baselines", "qms_id", "VARCHAR(100)"),
            ("requirements", "statement", "TEXT"),
            ("requirements", "req_type", "VARCHAR(50) DEFAULT 'functional'"),
            ("requirements", "source_provider_id", "INTEGER"),
            ("requirements", "source_session_id", "INTEGER"),
            ("requirements", "source_reference", "VARCHAR(255)"),
            ("requirements", "rationale", "TEXT"),
            ("requirements", "use_case_actors", "VARCHAR(255)"),
            ("requirements", "use_case_preconditions", "TEXT"),
            ("requirements", "use_case_main_flow", "TEXT"),
            ("requirements", "use_case_alternate_flows", "TEXT"),
            ("requirements", "use_case_postconditions", "TEXT"),
            ("requirements", "quantified_target", "VARCHAR(255)"),
            ("requirements", "dependencies", "TEXT"),
            ("requirements", "is_baselined", "BOOLEAN DEFAULT 0"),
            ("requirements", "baseline_id", "INTEGER"),
            # Signature Add-on 3: Requirement Linter and Conflict Detector
            ("requirements", "clarity_score", "INTEGER"),
            ("requirements", "lint_findings", "TEXT"),
            ("reviews", "lint_score", "INTEGER"),
            ("reviews", "lint_findings", "TEXT"),
            # Phase 4: Review Procedure Engine
            ("reviews", "artifact_type", "VARCHAR(50)"),
            ("reviews", "artifact_id", "VARCHAR(100)"),
            ("reviews", "artifact_version", "VARCHAR(50)"),
            ("reviews", "moderator_id", "INTEGER"),
            ("reviews", "moderator_name", "VARCHAR(255)"),
            ("reviews", "author_id", "INTEGER"),
            ("reviews", "author_name", "VARCHAR(255)"),
            ("reviews", "reviewers_list", "TEXT"),
            ("reviews", "planned_date", "TIMESTAMP"),
            ("reviews", "actual_date", "TIMESTAMP"),
            ("reviews", "entry_criteria_checked", "BOOLEAN DEFAULT 0"),
            ("reviews", "entry_criteria_notes", "TEXT"),
            ("reviews", "checklist_results", "TEXT"),
            ("reviews", "decision", "VARCHAR(50)"),
            ("reviews", "exit_criteria", "TEXT"),
            ("reviews", "exit_criteria_met", "BOOLEAN DEFAULT 0"),
            ("reviews", "rework_owner", "VARCHAR(255)"),
            ("reviews", "rework_due_date", "TIMESTAMP"),
            ("reviews", "parent_review_id", "INTEGER"),
            ("reviews", "is_closed", "BOOLEAN DEFAULT 0"),
            # Phase 4: Stage C Analysis Flags & Documents
            ("analysis_flags", "unmet_reason", "TEXT"),
            ("analysis_flags", "analysed_by_name", "VARCHAR(255)"),
            ("analysis_flags", "is_passed", "BOOLEAN DEFAULT 0"),
            # Phase 4: Estimation Procedure
            ("impact_estimations", "qms_id", "VARCHAR(100)"),
            ("impact_estimations", "estimation_code", "VARCHAR(50)"),
            ("impact_estimations", "requirement_set_id", "VARCHAR(100)"),
            ("impact_estimations", "change_request_id", "INTEGER"),
            ("impact_estimations", "method", "VARCHAR(50) DEFAULT 'three-point'"),
            ("impact_estimations", "assumptions", "TEXT"),
            ("impact_estimations", "requirements_effort", "FLOAT DEFAULT 0.0"),
            ("impact_estimations", "design_effort", "FLOAT DEFAULT 0.0"),
            ("impact_estimations", "development_effort", "FLOAT DEFAULT 0.0"),
            ("impact_estimations", "testing_effort", "FLOAT DEFAULT 0.0"),
            ("impact_estimations", "review_effort", "FLOAT DEFAULT 0.0"),
            ("impact_estimations", "management_effort", "FLOAT DEFAULT 0.0"),
            ("impact_estimations", "total_effort", "FLOAT DEFAULT 0.0"),
            ("impact_estimations", "optimistic_effort", "FLOAT"),
            ("impact_estimations", "most_likely_effort", "FLOAT"),
            ("impact_estimations", "pessimistic_effort", "FLOAT"),
            ("impact_estimations", "expected_effort", "FLOAT"),
            ("impact_estimations", "contingency_percent", "FLOAT DEFAULT 15.0"),
            ("impact_estimations", "contingency_days", "FLOAT DEFAULT 0.0"),
            ("impact_estimations", "schedule_weeks", "FLOAT"),
            ("impact_estimations", "schedule_start_date", "TIMESTAMP"),
            ("impact_estimations", "schedule_end_date", "TIMESTAMP"),
            ("impact_estimations", "resources_allocated", "TEXT"),
            ("impact_estimations", "conflict_flag", "BOOLEAN DEFAULT 0"),
            ("impact_estimations", "mitigation", "TEXT"),
            ("impact_estimations", "review_id", "INTEGER"),
            ("impact_estimations", "ceo_decision", "VARCHAR(50) DEFAULT 'Pending'"),
            ("impact_estimations", "ceo_comments", "TEXT"),
            ("impact_estimations", "actual_effort", "FLOAT"),
            ("impact_estimations", "actual_cost", "FLOAT"),
            ("impact_estimations", "actual_schedule_weeks", "FLOAT"),
            ("impact_estimations", "variance_percent", "FLOAT"),
            ("impact_estimations", "variance_explanation", "TEXT"),
            ("impact_estimations", "variance_updated_at", "TIMESTAMP"),
            ("impact_estimations", "revised_plan_data", "TEXT"),
            ("impact_estimations", "parent_estimation_id", "INTEGER"),
            ("impact_estimations", "is_current", "BOOLEAN DEFAULT 1"),
            ("impact_estimations", "simulation_seed", "INTEGER DEFAULT 42"),
            ("impact_estimations", "simulation_method", "VARCHAR(50) DEFAULT 'beta-pert'"),
            ("impact_estimations", "simulation_runs", "INTEGER DEFAULT 10000"),
            ("impact_estimations", "simulation_p50_effort", "FLOAT"),
            ("impact_estimations", "simulation_p80_effort", "FLOAT"),
            ("impact_estimations", "simulation_p90_effort", "FLOAT"),
            ("impact_estimations", "simulation_p50_schedule", "FLOAT"),
            ("impact_estimations", "simulation_p80_schedule", "FLOAT"),
            ("impact_estimations", "simulation_p90_schedule", "FLOAT"),
            ("impact_estimations", "simulation_results", "TEXT"),
            ("reviews", "independence_data", "TEXT"),
        ]:
            try:
                conn.execute(text(f"ALTER TABLE {tbl} ADD COLUMN {col} {col_type};"))
                conn.commit()
            except Exception:
                pass

        # Data migration: Map legacy payment_transaction to transaction with TXN-DUP
        try:
            conn.execute(text("UPDATE defects SET category = 'transaction', sub_type = 'TXN-DUP' WHERE category = 'payment_transaction';"))
            conn.execute(text("UPDATE defects SET sub_type = 'TXN-DUP' WHERE category = 'transaction' AND (sub_type IS NULL OR sub_type = '');"))
            conn.commit()
        except Exception:
            pass

    db = session or SessionLocal()
    try:
        is_clean = clean_mode or os.getenv("WORKSPACE_MODE", "").lower() == "clean"
        if is_clean:
            print("[*] Clean workspace initialization: creating administrator account only...")
            seed_admin_only(db)
        else:
            print("[*] Standard workspace initialization: checking baseline governance records...")
            seed_users(db)
            seed_phase3_ecommerce_data(db)
            migrate_qms_unique_ids(db)
            migrate_audit_hash_chain(db, bind_engine=target_engine)
            ensure_audit_triggers(bind_engine=target_engine)
            sync_inbox_demo_state(db)
            seed_phase4_procedure_and_estimation_data(db)
        print("[+] Database initialization complete.")
    finally:
        if not session:
            db.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SmartQMS Database Initializer and Seeder")
    parser.add_argument("--reset", action="store_true", help="Drop all tables and recreate schema (DEV ONLY)")
    parser.add_argument("--clean", action="store_true", help="Initialize empty production database with administrator only")
    args = parser.parse_args()

    init_db(drop_all=args.reset, clean_mode=args.clean)
