from django.urls import path
from .views import *

urlpatterns = [
    path('', MaterialListView.as_view(), name='material_list'),
    path('create/', MaterialCreateView.as_view(), name='material_create'),
    path('update/<int:pk>/', MaterialUpdateView.as_view(), name='material_update'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('product/<int:pk>/', ProductListView.as_view(), name='product_list'),
    path('users/', UserListView.as_view(), name='user_list'),
    path('users/<int:pk>/role/', UserRoleUpdateView.as_view(), name='user_role_update'),
]
