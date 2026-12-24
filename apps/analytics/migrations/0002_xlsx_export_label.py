from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("analytics", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="exportjob",
            name="export_format",
            field=models.CharField(
                choices=[("csv", "CSV"), ("xlsx", "Excel workbook (XLSX)")],
                default="csv",
                max_length=8,
            ),
        ),
    ]
