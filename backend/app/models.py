from sqlalchemy import (
    Column, Integer, String, Float, Boolean, ForeignKey, DateTime, Text, JSON, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .db import Base

class Business(Base):
    __tablename__ = "businesses"
    id = Column(Integer, primary_key=True)

    name = Column(String, nullable=True)
    industry = Column(String, nullable=False)             # simple string enum; NAICS later
    state = Column(String, nullable=False)                # e.g., "TX"
    time_in_business_months = Column(Integer, nullable=False)
    annual_revenue = Column(Float, nullable=True)

    industry_experience_years = Column(Integer, nullable=True)  # used by some startup rules
    fleet_size = Column(Integer, nullable=True)                 # used by trucking rules

    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Guarantor(Base):
    __tablename__ = "guarantors"
    id = Column(Integer, primary_key=True)

    fico = Column(Integer, nullable=False)
    is_us_citizen = Column(Boolean, nullable=True)

    has_bankruptcy = Column(Boolean, default=False)
    bankruptcy_discharge_years_ago = Column(Integer, nullable=True)

    has_tax_lien = Column(Boolean, default=False)
    has_judgement = Column(Boolean, default=False)
    has_foreclosure = Column(Boolean, default=False)
    has_repossession = Column(Boolean, default=False)
    recent_collections_or_chargeoffs_years = Column(Integer, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

class BusinessCredit(Base):
    __tablename__ = "business_credits"
    id = Column(Integer, primary_key=True)

    paynet_score = Column(Integer, nullable=True)
    num_tradelines = Column(Integer, nullable=True)
    comparable_installment_percent = Column(Integer, nullable=True)  # e.g. 70

    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Equipment(Base):
    __tablename__ = "equipments"
    id = Column(Integer, primary_key=True)

    type = Column(String, nullable=False)           # "truck", "trailer", "construction", ...
    year = Column(Integer, nullable=True)
    mileage = Column(Integer, nullable=True)
    hours = Column(Integer, nullable=True)

    purchase_type = Column(String, nullable=True)  # "dealer", "private_party", "sale_leaseback"
    is_titled_asset = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

class LoanRequest(Base):
    __tablename__ = "loan_requests"
    id = Column(Integer, primary_key=True)

    amount = Column(Integer, nullable=False)
    term_months = Column(Integer, nullable=False)
    down_payment_percent = Column(Integer, nullable=True)
    soft_cost_percent = Column(Integer, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

class LoanApplication(Base):
    __tablename__ = "loan_applications"
    id = Column(Integer, primary_key=True)

    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    guarantor_id = Column(Integer, ForeignKey("guarantors.id"), nullable=False)
    business_credit_id = Column(Integer, ForeignKey("business_credits.id"), nullable=False)
    equipment_id = Column(Integer, ForeignKey("equipments.id"), nullable=False)
    loan_request_id = Column(Integer, ForeignKey("loan_requests.id"), nullable=False)

    status = Column(String, default="draft")  # draft/submitted
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    business = relationship("Business")
    guarantor = relationship("Guarantor")
    business_credit = relationship("BusinessCredit")
    equipment = relationship("Equipment")
    loan_request = relationship("LoanRequest")

class Lender(Base):
    __tablename__ = "lenders"
    id = Column(String, primary_key=True)  # "advantage", "apex" ...
    name = Column(String, nullable=False)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    policy_versions = relationship("PolicyVersion", back_populates="lender")

class PolicyVersion(Base):
    __tablename__ = "policy_versions"
    id = Column(Integer, primary_key=True)

    lender_id = Column(String, ForeignKey("lenders.id"), nullable=False)
    version = Column(String, nullable=False)
    status = Column(String, default="draft")  # draft/active/archived

    policy_json = Column(JSON, nullable=False)  # JSONB in Postgres (JSON in SQLAlchemy)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    lender = relationship("Lender", back_populates="policy_versions")

    __table_args__ = (UniqueConstraint("lender_id", "version", name="uq_lender_version"),)

class UnderwritingRun(Base):
    __tablename__ = "underwriting_runs"
    id = Column(Integer, primary_key=True)
    application_id = Column(Integer, ForeignKey("loan_applications.id"), nullable=False)

    status = Column(String, default="pending")  # pending/running/completed/failed
    error = Column(Text, nullable=True)

    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    application = relationship("LoanApplication")
    results = relationship("MatchResult", back_populates="run")

class MatchResult(Base):
    __tablename__ = "match_results"
    id = Column(Integer, primary_key=True)
    run_id = Column(Integer, ForeignKey("underwriting_runs.id"), nullable=False)
    lender_id = Column(String, ForeignKey("lenders.id"), nullable=False)
    policy_version_id = Column(Integer, ForeignKey("policy_versions.id"), nullable=False)

    eligible = Column(Boolean, nullable=False)
    selected_program_id = Column(String, nullable=True)
    fit_score = Column(Integer, nullable=False, default=0)

    rejection_reasons = Column(JSON, nullable=False, default=list)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    run = relationship("UnderwritingRun", back_populates="results")
    rule_evaluations = relationship("RuleEvaluation", back_populates="match_result")

class RuleEvaluation(Base):
    __tablename__ = "rule_evaluations"
    id = Column(Integer, primary_key=True)
    match_result_id = Column(Integer, ForeignKey("match_results.id"), nullable=False)

    rule_id = Column(String, nullable=False)
    passed = Column(Boolean, nullable=False)

    fact_value = Column(JSON, nullable=True)
    expected = Column(JSON, nullable=True)
    message = Column(Text, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    match_result = relationship("MatchResult", back_populates="rule_evaluations")
