from django import template

register = template.Library()

@register.filter
def display_name(user):
    """
    Display a user-friendly name for the user.
    Shows full name if available, otherwise username (but not email).
    """
    if user.first_name and user.last_name:
        return f"{user.first_name} {user.last_name}"
    elif user.first_name:
        return user.first_name
    elif user.last_name:
        return user.last_name
    else:
        # If no name is set, show username but hide if it looks like an email
        if '@' in user.username:
            return user.username.split('@')[0]  # Show part before @
        return user.username