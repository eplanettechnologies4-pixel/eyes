from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError as DRFValidationError
from rest_framework.views import exception_handler
from django.core.exceptions import ValidationError as DjangoValidationError


class BusinessRuleError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Operation violates a business rule."
    default_code = "business_rule_error"

    def __init__(self, detail=None, code=None, fields=None):
        resolved_code = code or self.default_code
        super().__init__(detail=detail or self.default_detail, code=resolved_code)
        self.code = resolved_code
        self.fields = fields or {}


def custom_exception_handler(exc, context):
    if isinstance(exc, DjangoValidationError):
        detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        exc = DRFValidationError(detail=detail)

    response = exception_handler(exc, context)
    if response is None:
        return None

    code = getattr(exc, "default_code", "error")
    if isinstance(exc, DRFValidationError):
        code = "validation_error"
    elif response.status_code == 403:
        code = "permission_denied"
    elif response.status_code == 401:
        code = "authentication_failed"
    elif response.status_code == 404:
        code = "not_found"

    fields = {}
    message = "Request failed."

    if isinstance(exc, BusinessRuleError) and exc.fields:
        fields = exc.fields
        message = str(exc.detail)
    elif isinstance(response.data, dict):
        if "detail" in response.data:
            message = str(response.data["detail"])
        else:
            fields = {
                k: v if isinstance(v, list) else [str(v)]
                for k, v in response.data.items()
            }
            first_key = next(iter(fields), None)
            if first_key:
                first_msg = fields[first_key][0] if isinstance(fields[first_key], list) else str(fields[first_key])
                message = f"{first_key}: {first_msg}" if first_key != "non_field_errors" else str(first_msg)
    elif isinstance(response.data, list) and response.data:
        message = str(response.data[0])

    response.data = {
        "success": False,
        "error": {
            "code": str(code),
            "message": message,
            "fields": fields,
        },
    }
    return response


def api_success(data=None, message="OK", status_code=status.HTTP_200_OK):
    from rest_framework.response import Response

    return Response(
        {
            "success": True,
            "data": data if data is not None else {},
            "message": message,
        },
        status=status_code,
    )
