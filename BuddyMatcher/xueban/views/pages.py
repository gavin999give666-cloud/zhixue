"""页面渲染视图。都是简单的模板响应，不含业务逻辑。"""

from django.shortcuts import render


def index(request):
    return render(request, 'index.html')


def dashboard(request):
    return render(request, 'dashboard.html')


def find_partner(request):
    return render(request, 'find_partner.html')


def study_partner(request):
    return render(request, 'study_partner.html')


def my_group(request):
    return render(request, 'my_group.html')


def post_square(request):
    return render(request, 'post_square.html')


def growth_track(request):
    return render(request, 'growth_track.html')


def resource_station(request):
    return render(request, 'resource_station.html')


def settings_view(request):
    return render(request, 'settings.html')


def resource_explore(request):
    return render(request, 'resource_explore.html')


def login_view(request):
    return render(request, 'login.html')


def register_step1(request):
    return render(request, 'register_step1.html')


def register_step2(request):
    return render(request, 'register_step2.html')


def register_step3(request):
    return render(request, 'register_step3.html')


def help_guide(request):
    return render(request, 'help_guide.html')


def help_faq(request):
    return render(request, 'help_faq.html')


def help_feedback(request):
    return render(request, 'help_feedback.html')
