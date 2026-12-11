from django import forms

from .models import User

# Names that could be mistaken for the site or its staff. Lowercase.
RESERVED_USERNAMES = {
    "admin",
    "administrator",
    "anonymous",
    "api",
    "bespoke",
    "bespoke_library",
    "bespokelibrary",
    "deleted",
    "help",
    "mod",
    "moderator",
    "none",
    "null",
    "official",
    "owner",
    "root",
    "security",
    "settings",
    "staff",
    "studio",
    "support",
    "system",
}


class UsernameForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["username"]
        help_texts = {"username": "3 to 20 letters, numbers or underscores."}

    def clean_username(self):
        username = self.cleaned_data["username"]
        if username.lower() in RESERVED_USERNAMES:
            raise forms.ValidationError("That username isn't available.")
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("That username is taken.")
        return username
