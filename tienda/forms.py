from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction

from .models import (
    Cliente,
    DetallePedido,
    Empleado,
    MensajeContacto,
    Pedido,
    Producto,
    Resena,
)


class RegistroForm(UserCreationForm):
    first_name = forms.CharField(label='Nombre', max_length=150, required=True)
    last_name = forms.CharField(label='Apellido', max_length=150, required=True)
    email = forms.EmailField(label='Correo electrónico', required=True)
    telefono = forms.CharField(label='Teléfono', max_length=15, required=True)
    direccion = forms.CharField(label='Dirección', max_length=255, required=False)
    ciudad = forms.CharField(label='Ciudad', max_length=80, required=False)
    codigo_postal = forms.CharField(label='Código postal', max_length=10, required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            'username',
            'first_name',
            'last_name',
            'email',
            'telefono',
            'direccion',
            'ciudad',
            'codigo_postal',
            'password1',
            'password2',
        )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Ya existe una cuenta registrada con ese correo.')
        return email

    def save(self, commit=True):
        with transaction.atomic():
            user = super().save(commit=False)
            user.first_name = self.cleaned_data['first_name'].strip()
            user.last_name = self.cleaned_data['last_name'].strip()
            user.email = self.cleaned_data['email']
            if commit:
                user.save()
                Cliente.objects.create(
                    usuario=user,
                    telefono=self.cleaned_data['telefono'].strip(),
                    direccion=self.cleaned_data.get('direccion', '').strip(),
                    ciudad=self.cleaned_data.get('ciudad', '').strip(),
                    codigo_postal=self.cleaned_data.get('codigo_postal', '').strip(),
                )
        return user


class PerfilClienteForm(forms.ModelForm):
    first_name = forms.CharField(label='Nombre', max_length=150, required=True)
    last_name = forms.CharField(label='Apellido', max_length=150, required=True)
    email = forms.EmailField(label='Correo electrónico', required=True)

    class Meta:
        model = Cliente
        fields = ('telefono', 'direccion', 'ciudad', 'codigo_postal')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.usuario_id:
            self.fields['first_name'].initial = self.instance.usuario.first_name
            self.fields['last_name'].initial = self.instance.usuario.last_name
            self.fields['email'].initial = self.instance.usuario.email

    def save(self, commit=True):
        cliente = super().save(commit=False)
        usuario = cliente.usuario
        usuario.first_name = self.cleaned_data['first_name'].strip()
        usuario.last_name = self.cleaned_data['last_name'].strip()
        usuario.email = self.cleaned_data['email'].strip().lower()
        if commit:
            with transaction.atomic():
                usuario.save()
                cliente.save()
        return cliente


class ContactoForm(forms.ModelForm):
    class Meta:
        model = MensajeContacto
        fields = ('nombre', 'correo', 'mensaje')


class ResenaForm(forms.ModelForm):
    calificacion = forms.TypedChoiceField(
        label='Calificación',
        choices=[
            (5, '5 - Excelente'),
            (4, '4 - Muy bueno'),
            (3, '3 - Bueno'),
            (2, '2 - Regular'),
            (1, '1 - Malo'),
        ],
        coerce=int,
    )

    class Meta:
        model = Resena
        fields = ('calificacion', 'comentario')


class ResenaPublicaForm(forms.ModelForm):
    producto = forms.ModelChoiceField(
        label='Producto',
        queryset=Producto.objects.filter(activo=True).order_by('nombre'),
    )
    calificacion = forms.TypedChoiceField(
        label='Calificación',
        choices=[
            (5, '5 - Excelente'),
            (4, '4 - Muy bueno'),
            (3, '3 - Bueno'),
            (2, '2 - Regular'),
            (1, '1 - Malo'),
        ],
        coerce=int,
    )

    class Meta:
        model = Resena
        fields = ('producto', 'calificacion', 'comentario')
        widgets = {'comentario': forms.Textarea(attrs={'rows': 4})}


class CheckoutForm(forms.Form):
    direccion_envio = forms.CharField(label='Dirección de envío', max_length=255, required=True)
    telefono_whatsapp = forms.CharField(
        label='Número de WhatsApp destino',
        max_length=20,
        required=False,
        initial='8311005278',
        widget=forms.TextInput(attrs={'placeholder': 'Ej. 8311005278'}),
    )
    notas = forms.CharField(
        label='Notas del pedido',
        required=False,
        widget=forms.Textarea(attrs={'rows': 3}),
    )
    carrito_json = forms.CharField(widget=forms.HiddenInput(), required=True)

    def clean_telefono_whatsapp(self):
        valor = self.cleaned_data.get('telefono_whatsapp', '')
        digitos = ''.join(c for c in valor if c.isdigit())
        if not digitos:
            return '528311005278'
        if len(digitos) < 10 or len(digitos) > 15:
            raise forms.ValidationError('Ingresa un número de WhatsApp válido (10 dígitos o con lada).')
        if len(digitos) == 10:
            digitos = '52' + digitos
        return digitos


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        exclude = ('slug', 'creado')


class PedidoPanelForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = ('cliente', 'empleado', 'estado', 'direccion_envio', 'notas', 'notificado')


class PedidoEstadoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = ('estado', 'empleado')


class DetallePedidoForm(forms.ModelForm):
    class Meta:
        model = DetallePedido
        fields = ('pedido', 'producto', 'talla', 'cantidad', 'precio_unitario')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['precio_unitario'].required = False


class ResenaPanelForm(forms.ModelForm):
    class Meta:
        model = Resena
        fields = ('producto', 'cliente', 'calificacion', 'comentario', 'aprobada')


class MensajePanelForm(forms.ModelForm):
    class Meta:
        model = MensajeContacto
        fields = ('nombre', 'correo', 'mensaje', 'leido')


class _UsuarioPerfilBaseForm(forms.ModelForm):
    username = forms.CharField(label='Usuario', max_length=150, required=True)
    first_name = forms.CharField(label='Nombre', max_length=150, required=False)
    last_name = forms.CharField(label='Apellido', max_length=150, required=False)
    email = forms.EmailField(label='Correo electrónico', required=False)
    password = forms.CharField(
        label='Contraseña',
        widget=forms.PasswordInput,
        required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.usuario_id:
            u = self.instance.usuario
            self.fields['username'].initial = u.username
            self.fields['first_name'].initial = u.first_name
            self.fields['last_name'].initial = u.last_name
            self.fields['email'].initial = u.email
        else:
            self.fields['password'].required = True

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        qs = User.objects.filter(username=username)
        if self.instance and self.instance.pk and self.instance.usuario_id:
            qs = qs.exclude(pk=self.instance.usuario_id)
        if qs.exists():
            raise forms.ValidationError('Este nombre de usuario ya está en uso.')
        return username

    def save(self, commit=True):
        perfil = super().save(commit=False)
        with transaction.atomic():
            if perfil.pk and perfil.usuario_id:
                usuario = perfil.usuario
            else:
                usuario = User()
            usuario.username = self.cleaned_data['username']
            usuario.first_name = self.cleaned_data.get('first_name', '').strip()
            usuario.last_name = self.cleaned_data.get('last_name', '').strip()
            usuario.email = self.cleaned_data.get('email', '').strip().lower()
            password = self.cleaned_data.get('password')
            if password:
                usuario.set_password(password)
            if commit:
                usuario.save()
                perfil.usuario = usuario
                perfil.save()
        return perfil


class ClientePanelForm(_UsuarioPerfilBaseForm):
    class Meta:
        model = Cliente
        fields = ('telefono', 'direccion', 'ciudad', 'codigo_postal')


class EmpleadoPanelForm(_UsuarioPerfilBaseForm):
    class Meta:
        model = Empleado
        fields = ('puesto', 'telefono', 'salario', 'fecha_contratacion', 'activo')
        widgets = {
            'fecha_contratacion': forms.DateInput(attrs={'type': 'date'}),
        }
