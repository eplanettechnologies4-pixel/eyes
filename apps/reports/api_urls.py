from django.urls import path

from .api_views import (
    AppointmentReportAPIView,
    DashboardDoctorsAPIView,
    DashboardOpticalOverviewAPIView,
    DashboardPatientFlowAPIView,
    DashboardPendingPaymentsAPIView,
    DashboardRecentActivityAPIView,
    DashboardRevenueAPIView,
    DashboardScheduleAPIView,
    DashboardSummaryAPIView,
    ExpenseReportAPIView,
    OpticalReportAPIView,
    PatientReportAPIView,
    ProfitLossReportAPIView,
    RevenueReportAPIView,
)

urlpatterns = [
    path("dashboard/summary/", DashboardSummaryAPIView.as_view(), name="api-dashboard-summary"),
    path("dashboard/revenue/", DashboardRevenueAPIView.as_view(), name="api-dashboard-revenue"),
    path("dashboard/patient-flow/", DashboardPatientFlowAPIView.as_view(), name="api-dashboard-flow"),
    path("dashboard/schedule/", DashboardScheduleAPIView.as_view(), name="api-dashboard-schedule"),
    path("dashboard/doctors/", DashboardDoctorsAPIView.as_view(), name="api-dashboard-doctors"),
    path("dashboard/pending-payments/", DashboardPendingPaymentsAPIView.as_view(), name="api-dashboard-pending"),
    path("dashboard/optical-overview/", DashboardOpticalOverviewAPIView.as_view(), name="api-dashboard-optical"),
    path("dashboard/recent-activity/", DashboardRecentActivityAPIView.as_view(), name="api-dashboard-activity"),
    path("reports/patients/", PatientReportAPIView.as_view(), name="api-report-patients"),
    path("reports/appointments/", AppointmentReportAPIView.as_view(), name="api-report-appointments"),
    path("reports/revenue/", RevenueReportAPIView.as_view(), name="api-report-revenue"),
    path("reports/optical/", OpticalReportAPIView.as_view(), name="api-report-optical"),
    path("reports/expenses/", ExpenseReportAPIView.as_view(), name="api-report-expenses"),
    path("reports/profit-loss/", ProfitLossReportAPIView.as_view(), name="api-report-pnl"),
]
