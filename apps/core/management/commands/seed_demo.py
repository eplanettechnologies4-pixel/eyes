import json
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.services import ensure_clinic_roles
from apps.appointments.models import Appointment
from apps.billing.services import create_invoice, record_payment, record_refund
from apps.cashregister.services import close_cash_day, open_cash_day
from apps.clinic.models import Branch, Clinic, ClinicSettings
from apps.clinic.services import generate_formatted_number
from apps.consultation.models import Visit
from apps.examinations.models import DiagnosisCatalog, EyeExamination, VisitDiagnosis
from apps.expenses.models import Expense
from apps.followups.services import create_followup_record
from apps.inventory.models import FrameDetail, LensDetail, Product
from apps.inventory.services import record_stock_movement
from apps.notifications.services import generate_clinic_notifications
from apps.optical.services import create_optical_order, transition_optical_order_status
from apps.patients.models import Patient, PatientMedicalHistory
from apps.prescriptions.models import MedicineCatalog, Prescription, PrescriptionItem
from apps.queue.models import QueueToken
from apps.staff.models import Doctor, DoctorSchedule, StaffProfile
from apps.suppliers.models import Supplier
from apps.suppliers.services import create_purchase_order, receive_purchase_items

User = get_user_model()

PAKISTANI_NAMES = [
    ("Muhammad Bilal", "Tariq Mehmood", "Male", "Lahore"),
    ("Ayesha Siddiqa", "Khalid Mahmood", "Female", "Lahore"),
    ("Hamza Usman", "Usman Ghani", "Male", "Rawalpindi"),
    ("Fatima Zahra", "Imran Ali", "Female", "Islamabad"),
    ("Zainab Naveed", "Naveed Akhtar", "Female", "Karachi"),
    ("Usman Farooq", "Farooq Ahmed", "Male", "Faisalabad"),
    ("Sanaullah Khan", "Hidayatullah Khan", "Male", "Peshawar"),
    ("Hira Salman", "Salman Butt", "Female", "Lahore"),
    ("Mian Arsalan", "Mian Aslam", "Male", "Multan"),
    ("Khadija Noor", "Noor Muhammad", "Female", "Sialkot"),
    ("Saad Qureshi", "Asif Qureshi", "Male", "Lahore"),
    ("Mariam Raza", "Raza Hussain", "Female", "Gujranwala"),
    ("Taimoor Malik", "Javed Malik", "Male", "Islamabad"),
    ("Nadia Batool", "Ghulam Abbas", "Female", "Lahore"),
    ("Hassan Raza", "Mubashir Raza", "Male", "Bahawalpur"),
    ("Amna Javed", "Javed Iqbal", "Female", "Lahore"),
    ("Faisal Mahmood", "Mahmood Alam", "Male", "Sargodha"),
    ("Sadia Anwar", "Anwar ul Haq", "Female", "Rawalpindi"),
    ("Kamran Akmal", "Akmal Hussain", "Male", "Lahore"),
    ("Mehwish Hayat", "Hayatullah", "Female", "Karachi"),
    ("Waqas Ahmed", "Nisar Ahmed", "Male", "Lahore"),
    ("Rida Fatima", "Sohail Ahmed", "Female", "Multan"),
    ("Danish Taimoor", "Taimoor Ali", "Male", "Islamabad"),
    ("Bushra Ansari", "Ansari Ahmad", "Female", "Lahore"),
    ("Imran Haider", "Haider Ali", "Male", "Faisalabad"),
    ("Zoya Nasir", "Nasir Khan", "Female", "Lahore"),
    ("Adnan Sami", "Samiullah", "Male", "Peshawar"),
    ("Nimra Khan", "Akbar Khan", "Female", "Lahore"),
    ("Shahzaib Hasan", "Hasan Raza", "Male", "Gujrat"),
    ("Mahira Humayun", "Humayun Saeed", "Female", "Karachi"),
    ("Rizwan Haider", "Ghulam Haider", "Male", "Lahore"),
    ("Anumta Qureshi", "Zafar Qureshi", "Female", "Rawalpindi"),
    ("Fahad Mustafa", "Mustafa Kamal", "Male", "Lahore"),
    ("Iqra Aziz", "Abdul Aziz", "Female", "Sialkot"),
    ("Asadullah Butt", "Rashid Butt", "Male", "Lahore"),
    ("Hania Amir", "Amir Sohail", "Female", "Islamabad"),
    ("Salman Ali", "Ali Sher", "Male", "Lahore"),
    ("Zara Noor", "Noor Alam", "Female", "Multan"),
    ("Umer Sharif", "Sharif Din", "Male", "Lahore"),
    ("Saba Qamar", "Qamar Zaman", "Female", "Gujranwala"),
]


class Command(BaseCommand):
    help = "Seed realistic fictional demo data for VISIONCARE Eye Clinic ERP."

    def handle(self, *args, **options):
        if getattr(settings, "APP_MODE", "demo") == "production":
            raise CommandError("seed_demo is strictly blocked when APP_MODE=production.")

        rng = random.Random(2026)
        today = timezone.localdate()

        with transaction.atomic():
            clinic, created = Clinic.objects.get_or_create(
                name="VisionCare Eye Hospital & Optical Centre",
                defaults={
                    "address": "48-B Jail Road, Shadman, Lahore",
                    "city": "Lahore",
                    "phone": "042-35874120",
                    "whatsapp": "0300-8451200",
                    "email": "care@visioncare.pk",
                    "website": "https://visioncare.pk",
                    "opening_hours": {"Mon-Sat": "09:00 AM - 08:00 PM", "Sun": "10:00 AM - 02:00 PM"},
                },
            )
            if not created and Patient.objects.filter(clinic=clinic).exists():
                self.stdout.write(self.style.WARNING("Demo data already seeded. Skipping duplicate creation."))
                return

            Branch.objects.get_or_create(
                clinic=clinic,
                name="Jail Road Main Hospital",
                defaults={"address": clinic.address, "phone": clinic.phone, "is_main": True},
            )
            ClinicSettings.objects.get_or_create(
                clinic=clinic,
                defaults={
                    "currency": "PKR",
                    "default_consultation_fee": Decimal("1800.00"),
                    "max_discount_percent": Decimal("25.00"),
                },
            )

            roles = ensure_clinic_roles(clinic)

            def make_user(username, first, last, role_name, designation, phone):
                u, _ = User.objects.get_or_create(
                    username=username,
                    defaults={
                        "clinic": clinic,
                        "role": roles[role_name],
                        "first_name": first,
                        "last_name": last,
                        "email": f"{username}@visioncare.pk",
                        "phone": phone,
                        "designation": designation,
                        "is_staff": role_name == "Admin",
                    },
                )
                u.set_password("VisionCare@2026")
                u.clinic = clinic
                u.role = roles[role_name]
                u.save()
                return u

            admin_u = make_user("admin", "Tariq", "Jamil", "Admin", "Medical Director", "0300-4000001")
            doc1_u = make_user("doctor", "Adeel", "Chaudhry", "Doctor", "Senior Vitreoretinal Surgeon", "0300-4000002")
            doc2_u = make_user("doctor2", "Sadia", "Mansoor", "Doctor", "Consultant Ophthalmologist", "0300-4000003")
            doc3_u = make_user("doctor3", "Kamran", "Sheikh", "Doctor", "Glaucoma & Cataract Specialist", "0300-4000004")
            doc4_u = make_user("doctor4", "Hina", "Qureshi", "Doctor", "Pediatric Optometrist", "0300-4000005")
            rec_u = make_user("reception", "Bilal", "Raza", "Receptionist", "Front Desk Lead", "0300-4000006")
            opt_u = make_user("optician", "Zeeshan", "Malik", "Optician", "Chief Optometrist & Dispenser", "0300-4000007")
            acc_u = make_user("accountant", "Farhan", "Siddiqui", "Accountant", "Senior Finance Officer", "0300-4000008")

            doc_specs = [
                (doc1_u, "DOC-001", "MBBS, FCPS (Ophth), FRCS", "Vitreoretinal & Refractive Surgery", Decimal("2500.00")),
                (doc2_u, "DOC-002", "MBBS, FCPS (Ophth)", "Cornea & Anterior Segment", Decimal("1800.00")),
                (doc3_u, "DOC-003", "MBBS, MS (Ophthalmology)", "Cataract & Glaucoma", Decimal("2000.00")),
                (doc4_u, "DOC-004", "B.Sc (Hons) Optometry, M.Phil", "Optometry & Pediatric Vision", Decimal("1200.00")),
            ]
            doctors = []
            for u, sid, qual, spec, fee in doc_specs:
                doc = Doctor.objects.create(
                    clinic=clinic, user=u, staff_id=sid, qualifications=qual, specialization=spec, consultation_fee=fee, is_available=True
                )
                for wd in range(6):
                    DoctorSchedule.objects.create(
                        clinic=clinic, doctor=doc, weekday=wd, start_time=time(9, 0), end_time=time(17, 0), slot_minutes=20, is_working=True
                    )
                doctors.append(doc)

            for idx, (su, dept) in enumerate([(rec_u, "Reception"), (opt_u, "Optical Shop"), (acc_u, "Finance")], start=1):
                StaffProfile.objects.create(
                    clinic=clinic, user=su, staff_id=f"STF-{idx:03d}", department=dept, joining_date=today - timedelta(days=365)
                )

            # Diagnoses & Medicines
            base_dir = Path(settings.BASE_DIR)
            diag_data = json.loads((base_dir / "fixtures" / "diagnoses.json").read_text(encoding="utf-8"))
            diagnoses = [
                DiagnosisCatalog.objects.create(
                    clinic=clinic, code=d["fields"]["code"], name=d["fields"]["name"], category=d["fields"]["category"]
                )
                for d in diag_data
            ]

            med_data = json.loads((base_dir / "fixtures" / "medicines.json").read_text(encoding="utf-8"))
            medicines = [MedicineCatalog.objects.create(clinic=clinic, **m) for m in med_data]

            # 5 Suppliers
            sup_names = [
                ("Al-Noor Optical Imports", "Tariq Mehmood", "0321-4112233"),
                ("Lahore Lens House", "Salman Butt", "0301-4223344"),
                ("Karachi MedPharma", "Nadeem Baig", "0333-4334455"),
                ("Punjab Surgical & Ophth", "Rizwan Shah", "0345-4445566"),
                ("VisionTech Frames Ltd", "Umair Khan", "0302-4556677"),
            ]
            suppliers = []
            for i, (cname, cp, ph) in enumerate(sup_names, start=1):
                suppliers.append(
                    Supplier.objects.create(
                        clinic=clinic, supplier_code=f"SUP-{i:04d}", company_name=cname, contact_person=cp, phone=ph, email=f"sales{i}@supplier.pk"
                    )
                )

            # 60 Frames + 40 Lenses + 30 Other Products
            frame_brands = ["Ray-Ban", "Oakley", "Carrera", "Gucci", "Tom Ford", "Vogue", "Polaroid", "Boss"]
            frame_types = ["Full Rim", "Half Rim", "Rimless"]
            materials = ["Acetate", "Titanium", "Metal", "TR90"]
            colors = ["Matte Black", "Tortoise", "Gunmetal", "Gold", "Navy Blue", "Burgundy"]
            frames = []
            for i in range(1, 61):
                brand = rng.choice(frame_brands)
                cost = Decimal(rng.randint(15, 65) * 100)
                price = cost + Decimal(rng.randint(12, 40) * 100)
                p = Product.objects.create(
                    clinic=clinic,
                    sku=f"FRM-{i:04d}",
                    barcode=f"896100{i:05d}",
                    name=f"{brand} Frame M{100 + i}",
                    category="Frames",
                    brand=brand,
                    model=f"M{100 + i}",
                    supplier=rng.choice(suppliers),
                    purchase_price=cost,
                    sale_price=price,
                    minimum_stock=5,
                )
                FrameDetail.objects.create(
                    clinic=clinic,
                    product=p,
                    frame_type=rng.choice(frame_types),
                    color=rng.choice(colors),
                    size=f"{rng.choice([50, 52, 54])}-18-140",
                    material=rng.choice(materials),
                )
                qty = rng.randint(2, 25) if i > 4 else rng.randint(1, 4)
                record_stock_movement(product=p, movement_type="OPENING", signed_quantity=qty, reason="Initial inventory", user=opt_u)
                frames.append(p)

            lenses = []
            lens_types = ["Single Vision", "Bifocal", "Progressive"]
            coatings = ["Anti-Reflective", "Blue Cut", "Photochromic", "Hard Coat"]
            for i in range(1, 41):
                lt = rng.choice(lens_types)
                coat = rng.choice(coatings)
                idx_val = rng.choice(["1.56", "1.61", "1.67", "1.74"])
                cost = Decimal(rng.randint(8, 40) * 100)
                price = cost + Decimal(rng.randint(10, 35) * 100)
                p = Product.objects.create(
                    clinic=clinic,
                    sku=f"LNS-{i:04d}",
                    barcode=f"896200{i:05d}",
                    name=f"{lt} {coat} ({idx_val})",
                    category="Spectacle Lenses",
                    brand="Essilor / Zeiss",
                    model=idx_val,
                    supplier=suppliers[1],
                    purchase_price=cost,
                    sale_price=price,
                    minimum_stock=6,
                )
                LensDetail.objects.create(
                    clinic=clinic, product=p, lens_type=lt, index=idx_val, sph_range="-10.00 to +8.00", cyl_range="-4.00", coating=coat
                )
                record_stock_movement(product=p, movement_type="OPENING", signed_quantity=rng.randint(4, 30), reason="Initial stock", user=opt_u)
                lenses.append(p)

            other_cats = ["Contact Lenses", "Eye Drops/Clinic Supplies", "Diagnostic Supplies", "Accessories"]
            other_products = []
            for i in range(1, 31):
                cat = rng.choice(other_cats)
                exp_d = today + timedelta(days=rng.randint(15, 240)) if "Drops" in cat else None
                p = Product.objects.create(
                    clinic=clinic,
                    sku=f"PRD-{i:04d}",
                    barcode=f"896300{i:05d}",
                    name=f"{cat.split('/')[0]} Item #{i}",
                    category=cat,
                    brand="VisionCare Supplies",
                    supplier=rng.choice(suppliers),
                    purchase_price=Decimal("250.00"),
                    sale_price=Decimal("550.00"),
                    minimum_stock=5,
                    expiry_date=exp_d,
                )
                record_stock_movement(product=p, movement_type="OPENING", signed_quantity=rng.randint(3, 40), reason="Opening stock", user=opt_u)
                other_products.append(p)

            # Purchase Orders
            for s in suppliers[:3]:
                po = create_purchase_order(
                    clinic,
                    supplier=s,
                    items=[{"product": rng.choice(frames), "quantity": 10, "unit_cost": Decimal("2200.00")}],
                    user=opt_u,
                )
                receive_purchase_items(po, [{"item_id": str(po.items.first().pk), "quantity": 10}], user=opt_u)

            # 40 Patients
            patients = []
            for i, (fname, father, gender, city) in enumerate(PAKISTANI_NAMES, start=1):
                pid = generate_formatted_number(clinic, "patient", "VC", pad=6)
                dob = date(rng.randint(1958, 2012), rng.randint(1, 12), rng.randint(1, 28))
                phone = f"03{rng.randint(0, 4)}{rng.randint(0, 9)}-{rng.randint(1000000, 9999999)}"
                p = Patient.objects.create(
                    clinic=clinic,
                    patient_id=pid,
                    full_name=fname,
                    father_husband_name=father,
                    gender=gender,
                    date_of_birth=dob,
                    phone=phone,
                    whatsapp=phone,
                    city=city,
                    address=f"House {rng.randint(1, 450)}, Block {rng.choice(['A', 'B', 'C', 'D'])}, {city}",
                    registration_date=today - timedelta(days=rng.randint(0, 45)),
                    assigned_doctor=rng.choice(doctors),
                    patient_source=rng.choice(["Walk-in", "Phone", "Online", "Referral"]),
                    created_by=rec_u,
                )
                PatientMedicalHistory.objects.create(
                    clinic=clinic,
                    patient=p,
                    allergies=rng.choice(["None", "None", "None", "Sulfa drugs", "Pollen / Dust"]),
                    diabetes_history=rng.choice(["No", "No", "Type 2 (4 yrs)", "Borderline"]),
                    bp_history=rng.choice(["Normal", "Normal", "Controlled on medication"]),
                    previous_glasses=rng.choice(["Yes - 2 years old", "None", "Reading glasses"]),
                )
                patients.append(p)

            # Closed Cash Register for past 5 days + Open for Today
            for d_off in range(5, 0, -1):
                past_d = today - timedelta(days=d_off)
                open_cash_day(clinic, opening_cash=Decimal("5000.00"), target_date=past_d, user=acc_u)

            open_cash_day(clinic, opening_cash=Decimal("5000.00"), target_date=today, user=acc_u)

            # 60+ Appointments + Visits + Exams + Prescriptions + Invoices
            all_visits = []
            all_rxs = []
            for idx in range(65):
                pat = patients[idx % len(patients)]
                doc = doctors[idx % len(doctors)]
                if idx < 45:
                    day_off = -rng.randint(1, 28)
                    ap_status = rng.choice(["Completed", "Completed", "Completed", "Cancelled", "No Show"])
                elif idx < 55:
                    day_off = 0
                    ap_status = rng.choice(["Scheduled", "Confirmed", "Checked In", "Waiting", "Completed"])
                else:
                    day_off = rng.randint(1, 14)
                    ap_status = rng.choice(["Scheduled", "Confirmed"])

                ap_date = today + timedelta(days=day_off)
                slot_hour = 9 + (idx % 8)
                slot_min = (idx % 3) * 20
                st = time(slot_hour, slot_min)
                et = (datetime.combine(ap_date, st) + timedelta(minutes=20)).time()

                appt = Appointment.objects.create(
                    clinic=clinic,
                    patient=pat,
                    doctor=doc,
                    date=ap_date,
                    start_time=st,
                    duration_minutes=20,
                    end_time=et,
                    appointment_type=rng.choice(["General Eye Checkup", "Vision Test", "Follow-up", "Eye Pressure Check"]),
                    status=ap_status,
                    source=rng.choice(["phone", "walk-in", "online"]),
                    created_by=rec_u,
                )

                if ap_status == "Completed" or (day_off < 0 and idx % 4 != 0):
                    vis_num = generate_formatted_number(clinic, "visit", "VIS", pad=6)
                    v = Visit.objects.create(
                        clinic=clinic,
                        visit_number=vis_num,
                        patient=pat,
                        doctor=doc,
                        appointment=appt if appt.status == "Completed" else None,
                        visit_date=ap_date,
                        chief_complaint=rng.choice(["Blurred distance vision", "Eye strain & headache", "Watering and itching", "Routine diabetes eye check", "Difficulty reading small print"]),
                        symptoms="Gradual onset",
                        duration_of_symptoms="3 weeks",
                        treatment_plan="Optical correction and lubricating drops",
                        follow_up_date=ap_date + timedelta(days=rng.choice([7, 14, 30])),
                        status="Completed",
                        completed_at=timezone.now() - timedelta(days=max(0, -day_off)),
                        created_by=doc.user,
                    )
                    all_visits.append(v)

                    diag = rng.choice(diagnoses)
                    VisitDiagnosis.objects.create(clinic=clinic, visit=v, diagnosis=diag, is_primary=True)

                    sph_od = rng.choice(["-1.25", "-2.50", "+1.00", "-0.75", "0.00"])
                    sph_os = rng.choice(["-1.50", "-2.25", "+1.25", "-0.50", "0.00"])
                    EyeExamination.objects.create(
                        clinic=clinic,
                        visit=v,
                        patient=pat,
                        doctor=doc,
                        examined_at=timezone.now() - timedelta(days=max(0, -day_off)),
                        od_ucva_distance=rng.choice(["6/12", "6/18", "6/24", "6/6"]),
                        os_ucva_distance=rng.choice(["6/12", "6/18", "6/24", "6/6"]),
                        od_bcva="6/6",
                        os_bcva="6/6",
                        od_final_sph=sph_od,
                        od_final_cyl="-0.50",
                        od_final_axis="90",
                        os_final_sph=sph_os,
                        os_final_cyl="-0.75",
                        os_final_axis="85",
                        pd_distance="62",
                        pd_near="60",
                        od_iop=Decimal(str(rng.randint(12, 21))),
                        os_iop=Decimal(str(rng.randint(12, 21))),
                        iop_method="Goldmann",
                        od_cornea="Clear",
                        os_cornea="Clear",
                        od_fundus="Normal disc & macula",
                        os_fundus="Normal disc & macula",
                    )

                    if len(all_rxs) < 44:
                        rx_num = generate_formatted_number(clinic, "prescription", "RX", pad=6)
                        rx = Prescription.objects.create(
                            clinic=clinic,
                            prescription_number=rx_num,
                            visit=v,
                            patient=pat,
                            doctor=doc,
                            type="Both",
                            lens_type=rng.choice(["Distance", "Reading", "Progressive"]),
                            od_sph=sph_od,
                            od_cyl="-0.50",
                            od_axis="90",
                            os_sph=sph_os,
                            os_cyl="-0.75",
                            os_axis="85",
                            pd_distance="62",
                            lens_recommendation="Blue Cut Anti-Reflective 1.61",
                            instructions="Use glasses regularly. Use drops as prescribed.",
                            follow_up_date=v.follow_up_date,
                        )
                        med = rng.choice(medicines)
                        PrescriptionItem.objects.create(
                            clinic=clinic,
                            prescription=rx,
                            medicine=med,
                            medicine_name=med.name,
                            strength=med.strength,
                            dosage=med.default_dosage,
                            frequency="TID",
                            duration="14 days",
                            quantity=1,
                        )
                        all_rxs.append(rx)

                    inv = create_invoice(
                        clinic=clinic,
                        patient=pat,
                        doctor=doc,
                        visit=v,
                        invoice_date=ap_date,
                        items=[{"category": "Consultation", "description": f"Consultation - {doc.full_name}", "quantity": 1, "unit_price": doc.consultation_fee}],
                        user=rec_u,
                    )
                    if idx % 5 != 0:
                        pay_amt = doc.consultation_fee if idx % 7 != 0 else (doc.consultation_fee / Decimal("2"))
                        pay = record_payment(
                            invoice=inv,
                            amount=pay_amt,
                            method=rng.choice(["Cash", "Cash", "Card", "JazzCash", "Easypaisa"]),
                            paid_at=timezone.now() - timedelta(days=max(0, -day_off)),
                            user=rec_u,
                        )
                        if idx == 3:
                            record_refund(payment=pay, amount=Decimal("500.00"), reason="Partial fee adjustment", user=acc_u)

            # Live Queue for Today
            for q_idx in range(1, 9):
                pat = patients[q_idx + 10]
                doc = doctors[q_idx % len(doctors)]
                st_choice = "In Consultation" if q_idx == 1 else ("Called" if q_idx == 2 else "Waiting")
                QueueToken.objects.create(
                    clinic=clinic,
                    date=today,
                    token_number=q_idx,
                    patient=pat,
                    doctor=doc,
                    visit_type="OPD Checkup",
                    priority="Urgent" if q_idx == 3 else "Normal",
                    status=st_choice,
                    check_in_time=timezone.now() - timedelta(minutes=q_idx * 9),
                )

            # 25+ Optical Orders across all statuses
            opt_statuses = ["New", "Processing", "Quality Check", "Ready", "Delivered"]
            for i in range(26):
                pat = patients[i % len(patients)]
                fr = frames[i % len(frames)]
                ln = lenses[i % len(lenses)]
                order = create_optical_order(
                    clinic,
                    patient=pat,
                    prescription=all_rxs[i % len(all_rxs)] if all_rxs else None,
                    items=[
                        {"product": fr, "description": fr.name, "quantity": 1, "unit_price": fr.sale_price},
                        {"product": ln, "description": ln.name, "quantity": 1, "unit_price": ln.sale_price},
                    ],
                    advance_paid=Decimal("2000.00"),
                    expected_delivery=today + timedelta(days=rng.randint(-1, 5)),
                    user=opt_u,
                )
                target_st = opt_statuses[i % len(opt_statuses)]
                if target_st != "New":
                    transition_optical_order_status(order, to_status=target_st, note="Demo progression", user=opt_u)

            # 30 days of Expenses
            exp_cats = ["Rent", "Salaries", "Electricity", "Internet", "Medical Supplies", "Maintenance", "Marketing"]
            for d_off in range(30):
                e_date = today - timedelta(days=d_off)
                if d_off > 5 or d_off == 0:
                    exp_id = generate_formatted_number(clinic, "expense", "EXP", pad=5)
                    Expense.objects.create(
                        clinic=clinic,
                        expense_id=exp_id,
                        category=rng.choice(exp_cats),
                        description=f"Monthly clinic operational expense #{d_off + 1}",
                        amount=Decimal(rng.randint(15, 120) * 100),
                        date=e_date,
                        paid_to="Clinic Vendor",
                        payment_method=rng.choice(["Cash", "Bank Transfer"]),
                        created_by=acc_u,
                    )

            # Follow-ups (Overdue, Due Today, Upcoming)
            for idx, delta in enumerate([-4, -2, 0, 0, 2, 5, 10]):
                create_followup_record(
                    clinic=clinic,
                    patient=patients[idx],
                    doctor=doctors[idx % len(doctors)],
                    follow_up_date=today + timedelta(days=delta),
                    diagnosis_summary=diagnoses[idx % len(diagnoses)].name,
                    user=doc1_u,
                )

            # Close past 5 days cash register cleanly
            from apps.cashregister.models import CashRegisterDay

            for past_day in CashRegisterDay.objects.filter(clinic=clinic, date__lt=today):
                from apps.cashregister.services import recompute_day_totals

                recompute_day_totals(past_day)
                close_cash_day(past_day, actual_cash=past_day.expected_cash, notes="End of day verified", user=acc_u)

            generate_clinic_notifications(clinic)
            self.stdout.write(self.style.SUCCESS("VISIONCARE demo data seeded successfully!"))
