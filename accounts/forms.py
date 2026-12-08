from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from learning_core import rut as R

from .models import Profile


def clean_rut_field(raw: str, exclude_profile=None) -> str:
    try:
        value = R.clean(raw)
    except R.RutError as exc:
        raise forms.ValidationError(str(exc))
    taken = Profile.objects.filter(rut=value)
    if exclude_profile is not None:
        taken = taken.exclude(pk=exclude_profile.pk)
    if taken.exists() or get_user_model().objects.filter(username__iexact=value).exclude(
            pk=getattr(exclude_profile, "user_id", None)).exists():
        raise forms.ValidationError("Ya existe una cuenta con ese RUT. Ingresa con tu RUT y tu contraseña.")
    return value


def find_course(code: str):
    from school.models import Course
    code = (code or "").strip().upper()
    if not code:
        return None
    course = Course.objects.filter(code=code).first()
    if course is None:
        raise forms.ValidationError("No existe un curso con ese código. Revísalo con tu profesor/a.")
    if not course.active:
        raise forms.ValidationError("Ese curso ya no acepta inscripciones. Consulta a tu profesor/a.")
    return course


class SignupForm(UserCreationForm):
    """Registro con nombre, RUT (que también sirve para ingresar) y código de curso opcional."""
    full_name = forms.CharField(label="Nombre completo", max_length=160,
                                help_text="Como quieres que aparezca en tu certificado.")
    rut = forms.CharField(label="RUT", max_length=14, help_text="Por ejemplo 12.345.678-5. Con él ingresas a la app.")
    email = forms.EmailField(label="Correo", required=False)
    course_code = forms.CharField(label="Código de curso (opcional)", max_length=12, required=False,
                                  help_text="Te lo entrega tu profesor/a. Si estudias por tu cuenta, déjalo vacío.")
    remember = forms.BooleanField(label="Mantener la sesión abierta en este equipo", required=False,
                                  help_text="Recomendado solo en tu propio teléfono o computador (o en la app instalada).")

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("email",)

    field_order = ["full_name", "rut", "email", "course_code", "password1", "password2", "remember"]

    def clean_full_name(self):
        name = " ".join(self.cleaned_data["full_name"].split())
        if len(name) < 3:
            raise forms.ValidationError("Escribe tu nombre y apellido.")
        return name

    def clean_rut(self):
        return clean_rut_field(self.cleaned_data["rut"])

    def clean_course_code(self):
        self.course = find_course(self.cleaned_data.get("course_code"))
        return (self.cleaned_data.get("course_code") or "").strip().upper()

    def _post_clean(self):
        # El usuario se identifica con su RUT: se fija antes de validar la contraseña (que no debe parecerse al RUT).
        if self.cleaned_data.get("rut"):
            self.instance.username = self.cleaned_data["rut"]
        super()._post_clean()

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["rut"]
        parts = self.cleaned_data["full_name"].split(" ", 1)
        user.first_name = parts[0][:150]
        user.last_name = (parts[1] if len(parts) > 1 else "")[:150]
        if commit:
            user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.full_name = self.cleaned_data["full_name"]
            profile.display_name = profile.display_name or parts[0][:80]
            profile.rut = self.cleaned_data["rut"]
            profile.course = getattr(self, "course", None)
            profile.save()
        return user


class ProfileForm(forms.ModelForm):
    rut = forms.CharField(label="RUT", max_length=14, required=False,
                          help_text="Aparece en tu certificado. Si lo agregas, también puedes ingresar con él.")
    course_code = forms.CharField(label="Código de curso", max_length=12, required=False,
                                  help_text="Escríbelo para unirte al curso de tu profesor/a (o para cambiarte de curso).")

    class Meta:
        model = Profile
        fields = [
            "full_name", "display_name", "position", "institution", "specialty", "interests",
            "paper_familiarity", "reference_voice", "no_mic_mode", "keep_recordings_days",
        ]
        widgets = {"interests": forms.Textarea(attrs={"rows": 3})}
        labels = {"reference_voice": "Acento de los audios", "display_name": "Cómo quieres que te salude la app"}
        help_texts = {
            "full_name": "Como quieres que aparezca en tu certificado.",
            "specialty": "Elige los ejemplos y textos de tu área cuando un ejercicio tiene variantes.",
        }

    field_order = ["full_name", "rut", "course_code", "display_name"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["reference_voice"].choices = [
            ("en-US", "Estadounidense (recomendado)"),
            ("en-GB", "Británico"),
            ("intl", "Variado: el acento propio de cada audio"),
        ]
        self.fields["full_name"].required = True
        if self.instance.rut:
            self.initial["rut"] = R.pretty(self.instance.rut)
        if self.instance.course_id:
            self.initial["course_code"] = self.instance.course.code
        self.order_fields(self.field_order)

    def clean_rut(self):
        raw = (self.cleaned_data.get("rut") or "").strip()
        if not raw:
            if self.instance.rut:
                raise forms.ValidationError("El RUT no se puede borrar; si está mal, corrígelo.")
            return None
        return clean_rut_field(raw, exclude_profile=self.instance)

    def clean_course_code(self):
        code = (self.cleaned_data.get("course_code") or "").strip().upper()
        if self.instance.course_id and code == self.instance.course.code:
            self.course = self.instance.course          # mismo curso: no importa si ya cerró inscripciones
        else:
            self.course = find_course(code)
        return code

    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.rut = self.cleaned_data.get("rut")
        profile.course = self.course
        if commit:
            profile.save()
        return profile


REMEMBER_LABEL = "Mantener la sesión abierta en este equipo"
REMEMBER_HELP = ("Recomendado solo en tu propio teléfono o computador (o en la app instalada). "
                 "Si no lo marcas, la sesión se cierra al cerrar el navegador o la app.")


class RememberLoginForm(AuthenticationForm):
    remember = forms.BooleanField(label=REMEMBER_LABEL, required=False, help_text=REMEMBER_HELP)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "RUT o usuario"
        self.fields["username"].widget.attrs["placeholder"] = "12.345.678-5"

    def clean(self):
        raw = self.cleaned_data.get("username") or ""
        if R.looks_like_rut(raw) and R.is_valid(raw):
            value = R.clean(raw)
            # Cuentas antiguas con RUT en el perfil pero otro nombre de usuario
            prof = Profile.objects.filter(rut=value).select_related("user").first()
            self.cleaned_data["username"] = prof.user.get_username() if prof else value
        return super().clean()


def apply_remember(request, remember: bool) -> None:
    """Con «mantener», la sesión dura SESSION_COOKIE_AGE (90 días, renovable); sin él, hasta cerrar el navegador."""
    request.session.set_expiry(None if remember else 0)
