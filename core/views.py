from decimal import Decimal
from django.conf import settings
from django.db import transaction
from django.http import JsonResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from .models import Comercio, ItemPedido, Pedido, Producto
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST


#-------------------------------
#VISTA PARA MOSTRAR LA PAGINA DE INICIO CON LA LISTA DE COMERCIOS
#-------------------------------
def inicio(request):
    comercios = Comercio.objects.filter(activo=True)
    return render(request, "core/inicio.html", {"comercios": comercios})


#--------------------------------
#VISTA PARA MOSTRAR EL MENU DE UN COMERCIO Y PERMITIR HACER PEDIDOS
#--------------------------------
def menu_comercio(request, comercio_id):
    comercio = get_object_or_404(Comercio, id=comercio_id, activo=True)
    productos = comercio.productos.filter(disponible=True)
    tasa_bs = Decimal(str(settings.TASA_BS))
    error = None

    if request.method == "POST":
        nombre = request.POST.get("cliente_nombre", "").strip()
        telefono = request.POST.get("cliente_telefono", "").strip()

        items_seleccionados = []
        for producto in productos:
            raw_qty = request.POST.get(f"qty_{producto.id}", "0")
            try:
                qty = int(raw_qty)
            except ValueError:
                qty = 0
            if qty > 0:
                items_seleccionados.append((producto, qty))

        if not nombre or not telefono:
            error = "Debes indicar tu nombre y teléfono."
        elif not items_seleccionados:
            error = "Selecciona al menos un producto para hacer tu pedido."
        else:
            with transaction.atomic():
                pedido = Pedido.objects.create(
                    comercio=comercio,
                    cliente_nombre=nombre,
                    cliente_telefono=telefono,
                )
                for producto, qty in items_seleccionados:
                    ItemPedido.objects.create(
                        pedido=pedido,
                        producto=producto,
                        cantidad=qty,
                        precio_unitario_usd=producto.precio_usd,
                    )
                pedido.recalcular_total()
            return redirect("estado_pedido", codigo=pedido.codigo)

    return render(
        request,
        "core/menu.html",
        {
            "comercio": comercio,
            "productos": productos,
            "tasa_bs": tasa_bs,
            "error": error,
        },
    )

#--------------------------------
#VISTA PARA MOSTRAR EL ESTADO DE UN PEDIDO
#--------------------------------
def estado_pedido(request, codigo):
    pedido = get_object_or_404(Pedido, codigo=codigo)
    tasa_bs = Decimal(str(settings.TASA_BS))
    total_bs = (pedido.total_usd * tasa_bs).quantize(Decimal("0.01"))
    return render(
        request,
        "core/estado_pedido.html",
        {
            "pedido": pedido,
            "total_bs": total_bs,
            "tasa_bs": tasa_bs,
        },
    )

#--------------------------------
#VISTA PARA OBTENER EL ESTADO DE UN PEDIDO EN FORMATO JSON (API)
#--------------------------------
def api_estado_pedido(request, codigo):
    pedido = get_object_or_404(Pedido, codigo=codigo)
    return JsonResponse(
        {
            "codigo": pedido.codigo,
            "estado": pedido.estado,
            "estado_display": pedido.get_estado_display(),
            "pagado": pedido.pagado,
        }
    )

#--------------------------------
#VISTA PARA EL PANEL DEL COMERCIO (REQUIERE LOGIN)
#--------------------------------

@login_required
def panel_comercio(request):
    comercio = request.user.comercio
    pedidos = comercio.pedidos.order_by("-creado_en")
    return render(request, "core/panel_comercio.html", {"comercio": comercio, "pedidos": pedidos})