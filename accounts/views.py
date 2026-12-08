from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from assessment.models import DiagnosticResult
from curriculum import course_map
from review.services import due_count, next_due

from .forms import ProfileForm, RememberLoginForm, SignupForm, apply_remember
from .models import Profile, get_profile


def home(request):
    if not request.user.is_authenticated:
        return render(request, "home_public.html", {"cmap": course_map.load_map()})
    from assessment.levels_service import summary as level_summary
    profile = get_profile(request.user)
    return render(request, "home.html", {
        "ov": course_map.overview(request.user), "level": level_summary(request.user),
        "diagnostic": DiagnosticResult.objects.filter(user=request.user).first(),
        "due": due_count(request.user), "next_due": next_due(request.user),
        "profile": profile, "certificate": request.user.certificates.filter(revoked=False).first(),
    })


def signup(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = SignupForm(request.POST or None, initial={"course_code": request.GET.get("curso", "")})
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        apply_remember(request, form.cleaned_data.get("remember", False))
        course = Profile.objects.get(user=user).course
        messages.success(request, f"¡Bienvenido/a, {user.first_name}! Tu cuenta está lista"
                         + (f" e inscrita en el curso «{course.name}»." if course else ".")
                         + " Puedes empezar por el capítulo 1 o hacer la prueba de ubicación.")
        return redirect("home")
    return render(request, "accounts/signup.html", {"form": form})


@login_required
def profile_edit(request):
    profile = get_profile(request.user)
    form = ProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Perfil guardado.")
        return redirect("home")
    return render(request, "accounts/profile.html", {"form": form, "profile": profile})


class RememberLoginView(auth_views.LoginView):
    """Ingreso con la pregunta «¿Mantener la sesión abierta?» (pensada para la app instalada)."""
    form_class = RememberLoginForm
    template_name = "registration/login.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        apply_remember(self.request, form.cleaned_data.get("remember", False))
        return response
