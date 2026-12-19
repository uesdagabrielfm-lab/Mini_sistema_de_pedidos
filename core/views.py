from decimal import Decimal
import json
from django.conf import settings
from django.db import transaction
from django.http import JsonResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from .models import Comercio, ItemPedido, Pago, Pedido, Producto
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
import hashlib
import hmac
from django.views.decorators.csrf import csrf_exempt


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
    comercio = getattr(request.user, "comercio", None)
    if not comercio:
        return HttpResponseForbidden("Este usuario no tiene un comercio asignado.")

    pedidos = Pedido.objects.filter(comercio=comercio).prefetch_related("items__producto")
    return render(request,"core/panel.html",{"comercio": comercio,"pedidos": pedidos,"estados": Pedido.Estado.choices,},
    )
#--------------------------------
#VISTA PARA NOTIFICACIONES DE PAGO 
#--------------------------------

@csrf_exempt
@require_POST
def notificacion_pago(request):
    firma_recibida = request.headers.get("X-Firma", "")
    secreto = settings.PAYMENT_WEBHOOK_SECRET.encode("utf-8")
    firma_esperada = hmac.new(secreto, request.body, hashlib.sha256).hexdigest()

    if not hmac.compare_digest(firma_recibida, firma_esperada):
        return JsonResponse({"error": "Firma inválida"}, status=401)

    try:
        datos = json.loads(request.body)
        codigo_pedido = datos["pedido"]
        referencia = datos["referencia"]
        monto = Decimal(str(datos["monto"]))
    except Exception:
        return JsonResponse({"error": "Datos inválidos o incompletos"}, status=400)

    pedido = Pedido.objects.filter(codigo=codigo_pedido).first()
    if not pedido:
        return JsonResponse({"error": "Pedido no encontrado"}, status=404)

    if Pago.objects.filter(referencia=referencia).exists():
        return JsonResponse({"mensaje": "Pago ya procesado anteriormente"}, status=200)

    if monto != pedido.total_usd:
        return JsonResponse({"error": "El monto no coincide con el pedido"}, status=400)

    Pago.objects.create(
        pedido=pedido,
        referencia=referencia,
        monto_usd=monto,
    )
    pedido.pagado = True
    pedido.save()

    return JsonResponse({"mensaje": "Pago confirmado"}, status=200)


#--------------------------------
#VISTA PARA CAMBIAR EL ESTADO DE UN PEDIDO (REQUIERE LOGIN)
#--------------------------------
@login_required
@require_POST
def cambiar_estado_pedido(request, pedido_id):
    comercio = getattr(request.user, "comercio", None)
    if not comercio:
        return HttpResponseForbidden("Este usuario no tiene un comercio asignado.")

    pedido = get_object_or_404(Pedido, id=pedido_id, comercio=comercio)
    nuevo_estado = request.POST.get("estado")

    if nuevo_estado in Pedido.Estado.values:
        pedido.estado = nuevo_estado
        pedido.save()

    return redirect("panel_comercio")


