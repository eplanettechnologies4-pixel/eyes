from django.db.models import Q
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.appointments.models import Appointment
from apps.billing.models import Invoice
from apps.core.exceptions import api_success
from apps.optical.models import OpticalOrder
from apps.patients.models import Patient
from apps.prescriptions.models import Prescription


class GlobalSearchAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        q = (request.query_params.get("q") or "").strip()
        clinic = getattr(request.user, "clinic", None)
        if not clinic or len(q) < 2:
            return api_success({})

        results = {}

        if request.user.has_module_perm("patients", "view"):
            patients = Patient.objects.for_clinic(clinic).filter(
                Q(full_name__icontains=q) | Q(patient_id__icontains=q) | Q(phone__icontains=q) | Q(cnic__icontains=q)
            )[:6]
            results["Patients"] = [
                {
                    "title": f"{p.full_name} ({p.patient_id})",
                    "subtitle": f"{p.phone} • {p.city}",
                    "badge": p.status,
                    "url": f"/patients/{p.pk}/",
                }
                for p in patients
            ]

        if request.user.has_module_perm("appointments", "view"):
            appts = Appointment.objects.for_clinic(clinic).select_related("patient", "doctor", "doctor__user").filter(
                Q(patient__full_name__icontains=q) | Q(patient__patient_id__icontains=q) | Q(appointment_type__icontains=q)
            )[:5]
            results["Appointments"] = [
                {
                    "title": f"{a.patient.full_name} - {a.date} {a.start_time:%H:%M}",
                    "subtitle": f"{a.doctor.full_name} • {a.appointment_type}",
                    "badge": a.status,
                    "url": f"/appointments/?date={a.date.isoformat()}",
                }
                for a in appts
            ]

        if request.user.has_module_perm("billing", "view"):
            invs = Invoice.objects.for_clinic(clinic).select_related("patient").filter(
                Q(invoice_number__icontains=q) | Q(patient__full_name__icontains=q) | Q(patient__patient_id__icontains=q)
            )[:5]
            results["Invoices"] = [
                {
                    "title": f"{i.invoice_number} - {i.patient.full_name}",
                    "subtitle": f"Total PKR {i.grand_total:,.2f} • Balance PKR {i.balance:,.2f}",
                    "badge": i.status,
                    "url": f"/billing/invoices/{i.pk}/",
                }
                for i in invs
            ]

        if request.user.has_module_perm("optical", "view"):
            orders = OpticalOrder.objects.for_clinic(clinic).select_related("patient").filter(
                Q(order_number__icontains=q) | Q(patient__full_name__icontains=q) | Q(patient__patient_id__icontains=q)
            )[:5]
            results["Optical Orders"] = [
                {
                    "title": f"{o.order_number} - {o.patient.full_name}",
                    "subtitle": f"Total PKR {o.total:,.2f} • Due {o.expected_delivery or '-'}",
                    "badge": o.status,
                    "url": f"/optical/orders/{o.pk}/",
                }
                for o in orders
            ]

        if request.user.has_module_perm("prescriptions", "view"):
            rxs = Prescription.objects.for_clinic(clinic).select_related("patient", "doctor", "doctor__user").filter(
                Q(prescription_number__icontains=q) | Q(patient__full_name__icontains=q) | Q(patient__patient_id__icontains=q)
            )[:5]
            results["Prescriptions"] = [
                {
                    "title": f"{r.prescription_number} - {r.patient.full_name}",
                    "subtitle": f"{r.doctor.full_name} • {r.type}",
                    "badge": r.type,
                    "url": f"/prescriptions/{r.pk}/",
                }
                for r in rxs
            ]

        return api_success(results)
