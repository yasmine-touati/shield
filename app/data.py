from faker import Faker
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, func
from sqlalchemy.orm import declarative_base, sessionmaker

fake = Faker()
Base=declarative_base()

class Employee(Base):
    __tablename__ = "employees"
    id=Column(Integer, primary_key=True)
    name=Column(String)
    role=Column(String)
    salary=Column(Float)
    national_id=Column(String)
    manager=Column(String)

class HrTicket(Base):
    __tablename__ = "hr_tickets"
    id=Column(Integer, primary_key=True)
    category=Column(String)
    summary=Column(String)
    opened_by_role=Column(String)
    status=Column(String, default="open")
    created_at=Column(DateTime, server_default=func.now())

def seed_db(db_path="sqlite:///hr.db"):
    engine=create_engine(db_path)
    Base.metadata.create_all(engine)
    Session=sessionmaker(bind=engine)
    session=Session()

    if session.query(Employee).count() == 0:
        for _ in range(100):
            employee=Employee(
            name=fake.name(),
            role=fake.job(),
            salary=round(fake.random_number(digits=5), 2),
            national_id=fake.ssn(),
            manager=fake.name()
            )
            session.add(employee)

        session.commit()
    
    return engine