from decimal import Decimal
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from core.models import Comercio, Producto


class Command(BaseCommand):
    help = "Crea 2 comercios de prueba con productos y un usuario por comercio."

    def handle(self, *args, **options):
        datos = [
            {
                "username": "burger_admin",
                "password": "password123",
                "comercio": "Burger Express",
                "productos": [
                    ("Hamburguesa Clásica", Decimal("6.50")),
                    ("Hamburguesa Doble Queso", Decimal("8.50")),
                    ("Papas Fritas Grandes", Decimal("3.00")),
                    ("Refresco 500ml", Decimal("1.50")),
                ],
            },
            {
                "username": "pizza_admin",
                "password": "password123",
                "comercio": "Pizza Caracas",
                "productos": [
                    ("Pizza Margarita", Decimal("9.00")),
                    ("Pizza Pepperoni", Decimal("11.00")),
                    ("Tequeños (6 uds)", Decimal("4.50")),
                    ("Agua Mineral", Decimal("1.00")),
                ],
            },
        ]

        for item in datos:
            user, created = User.objects.get_or_create(username=item["username"])
            if created:
                user.set_password(item["password"])
                user.save()

            comercio, _ = Comercio.objects.get_or_create(
                usuario=user,
                defaults={"nombre": item["comercio"], "activo": True},
            )

            for nombre_prod, precio in item["productos"]:
                Producto.objects.get_or_create(
                    comercio=comercio,
                    nombre=nombre_prod,
                    defaults={"precio_usd": precio, "disponible": True},
                )

            self.stdout.write(
                self.style.SUCCESS(
                    f"Listo: {comercio.nombre} (URL: /c/{comercio.id}/ | Usuario: {item['username']} / {item['password']})"
                )
            )