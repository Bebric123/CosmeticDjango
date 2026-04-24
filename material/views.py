from django.shortcuts import render, redirect
from django.views.generic import ListView, UpdateView, CreateView, View
from .models import *
from django.db.models import Sum
from django.urls import reverse_lazy
from django.contrib import messages
from .forms import *

# Роли, которым разрешено выполнять действие.
# Измените названия ролей под те, что записаны в вашей БД.
ROLES_CAN_CREATE = ['Администратор']
ROLES_CAN_UPDATE = ['Администратор', 'Менеджер']
ROLES_CAN_MANAGE_USERS = ['Администратор']


class RoleRequiredMixin:
    allowed_roles = []

    def dispatch(self, request, *args, **kwargs):
        if 'user_id' not in request.session:
            messages.error(request, 'Необходимо войти в систему.')
            return redirect('login')
        role = request.session.get('role_name', '')
        if role not in self.allowed_roles:
            messages.error(
                request,
                f'У вас нет прав для этого действия. Ваша роль: «{role}».'
            )
            return redirect('material_list')
        return super().dispatch(request, *args, **kwargs)


class LoginView(View):
    template_name = 'login.html'

    def get(self, request):
        if 'user_id' in request.session:
            return redirect('material_list')
        return render(request, self.template_name, {'form': LoginForm()})

    def post(self, request):
        form = LoginForm(request.POST)
        if form.is_valid():
            login = form.cleaned_data['login']
            password = form.cleaned_data['password']
            try:
                user = Users.objects.select_related('role').get(login=login, password=password)
                request.session['user_id'] = user.id
                request.session['user_name'] = user.full_name
                request.session['role_name'] = user.role.name_role if user.role else ''
                messages.success(request, f'Добро пожаловать, {user.full_name}!')
                return redirect('material_list')
            except Users.DoesNotExist:
                messages.error(request, 'Неверный логин или пароль.')
        return render(request, self.template_name, {'form': form})


class LogoutView(View):
    def get(self, request):
        request.session.flush()
        messages.success(request, 'Вы вышли из системы.')
        return redirect('login')


class MaterialListView(ListView):
    model = Materials
    template_name = 'list_material.html'
    context_object_name = 'materials'

    def dispatch(self, request, *args, **kwargs):
        if 'user_id' not in request.session:
            messages.error(request, 'Необходимо войти в систему.')
            return redirect('login')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return Materials.objects.annotate(
            total_qty=Sum('materialproducts__qty_material_product')
        )


class MaterialUpdateView(RoleRequiredMixin, UpdateView):
    allowed_roles = ROLES_CAN_UPDATE
    model = Materials
    context_object_name = 'material'
    template_name = 'material_update.html'
    form_class = MaterialForm
    success_url = reverse_lazy('material_list')

    def form_valid(self, form):
        messages.success(self.request, 'Материал успешно обновлен')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Ошибка при обновлении материала')
        return super().form_invalid(form)


class MaterialCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = ROLES_CAN_CREATE
    model = Materials
    form_class = MaterialForm
    context_object_name = 'material'
    template_name = 'material_create.html'
    success_url = reverse_lazy('material_list')

    def form_valid(self, form):
        messages.success(self.request, 'Материал успешно создан')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Ошибка при создании материала')
        return super().form_invalid(form)


class UserListView(RoleRequiredMixin, ListView):
    allowed_roles = ROLES_CAN_MANAGE_USERS
    model = Users
    template_name = 'list_users.html'
    context_object_name = 'users'

    def get_queryset(self):
        return Users.objects.select_related('role').all()


class UserRoleUpdateView(RoleRequiredMixin, UpdateView):
    allowed_roles = ROLES_CAN_MANAGE_USERS
    model = Users
    form_class = UserRoleForm
    template_name = 'user_role_update.html'
    context_object_name = 'user_obj'
    success_url = reverse_lazy('user_list')

    def form_valid(self, form):
        messages.success(self.request, 'Роль пользователя успешно изменена.')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Ошибка при изменении роли.')
        return super().form_invalid(form)


class ProductListView(ListView):
    model = Materials
    template_name = 'list_product.html'
    context_object_name = 'products'

    def dispatch(self, request, *args, **kwargs):
        if 'user_id' not in request.session:
            messages.error(request, 'Необходимо войти в систему.')
            return redirect('login')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return MaterialProducts.objects.filter(material_id=self.kwargs['pk'])


def calculate_qty_product(self, id_type_product: int, id_type_material: int, qty_material: int, param1: float, param2: float):
    try:
        if qty_material <= 0 or param1 <= 0 or param2 <= 0:
            return -1
        
        if id_type_product is None or id_type_material is None:
            return -1

        type_product = ProductType.objects.get(id=id_type_product)
        type_material = MaterialType.objects.get(id=id_type_material)

        coeff_product = type_product.coeff_type
        percent_lost = type_material.percent_lost

        if coeff_product is None or percent_lost is None:
            return -1

        qty = param1 * param2 * coeff_product

        result = qty_material / qty * (1 - percent_lost / 100)

        return int(result)

    except Exception as e:
        return -1