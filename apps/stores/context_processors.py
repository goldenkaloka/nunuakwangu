def user_store_context(request):
    if request.user.is_authenticated and hasattr(request.user, 'store'):
        return {'user_store': request.user.store}
    return {'user_store': None}
