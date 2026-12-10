from flask import Blueprint, jsonify, request

from app.security import get_current_user, require_roles
from app.services.doctor_directory_service import list_doctors

doctors_bp = Blueprint('doctors', __name__, url_prefix='/api/v1/doctors')


@doctors_bp.route('', methods=['GET'])
@require_roles('patient', 'receptionist', 'doctor', 'administrator')
def get_doctors():
    include_inactive = False
    if request.args.get('includeInactive', '').lower() == 'true':
        user = get_current_user()
        if user is not None and user.role.role_name == 'administrator':
            include_inactive = True

    return jsonify({'data': {'items': list_doctors(include_inactive)}})
