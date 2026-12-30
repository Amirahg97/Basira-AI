class InventoryAgent:
    def __init__(self, products):
        self.products = products

    def analyze_inventory(self):
        low_stock_products = [
            product
            for product in self.products
            if 0 < product["stock"] <= 10
        ]
        out_of_stock_products = [
            product
            for product in self.products
            if product["stock"] <= 0
        ]

        best_selling_product = (
            max(
                self.products,
                key=lambda product: product["sold"]
            )
            if self.products
            else None
        )

        if not self.products:
            risk_level = "Low"
            summary = "لا توجد بيانات منتجات متاحة للتحليل."
        elif out_of_stock_products or low_stock_products:
            risk_level = "High"
            if out_of_stock_products and low_stock_products:
                summary = (
                    f"يوجد {len(out_of_stock_products)} منتج نافد و"
                    f"{len(low_stock_products)} منتج منخفض المخزون."
                )
            elif out_of_stock_products:
                summary = (
                    f"يوجد {len(out_of_stock_products)} منتج نافد من المخزون."
                )
            else:
                summary = f"يوجد {len(low_stock_products)} منتج منخفض المخزون."
        else:
            risk_level = "Low"
            summary = "جميع المنتجات لديها مخزون كافٍ."

        return {
            "agent": "InventoryAgent",
            "risk_level": risk_level,
            "summary": summary,
            "product_count": len(self.products),
            "total_units_sold": sum(
                max(float(product["sold"]), 0)
                for product in self.products
            ),
            "low_stock_products": low_stock_products,
            "out_of_stock_products": out_of_stock_products,
            "best_selling_product": best_selling_product,
            "recommendations": (
                []
                if not self.products
                else [
                    "إعادة توفير المنتجات منخفضة المخزون.",
                    "إعطاء أولوية للمنتج الأكثر مبيعًا.",
                    "مراجعة المخزون بشكل دوري."
                ]
            )
        }
