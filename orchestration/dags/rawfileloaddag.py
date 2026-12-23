from airflow.sdk import dag, task, Param
from airflow.providers.microsoft.azure.hooks.wasb import WasbHook
from pendulum import datetime

AZURE_CONN_ID = "azure_blob"
CONTAINER = "bronze"


@dag(
    dag_id="rawfileloading",
    description="This DAG checks the existence of the files for a given batch and, if they exist, loads them into the snowflake raw tables",
    schedule="@daily",
    start_date=datetime(2026, 10, 11, tz="America/New_York"),
    catchup=False,
    max_active_runs=1,
    params={
        "file_list": Param(
            default=[],
            title="File List",
            type="array"
        )
    }
)
def process_raw_load():
    # batch id represents the logical day of the run in yyyymmdd format
    # file_list param contains the files (tables) to load as part of the raw load

    @task
    def get_batchid(**context):
        return context["ds_nodash"]

    @task
    def get_file_list(**context):
        return list(context["params"]["file_list"])

    @task
    def raw_file_check(batch_id, file_list):
        # the connection is resolved at run time, not at DAG parse time
        hook = WasbHook(wasb_conn_id=AZURE_CONN_ID)
        missing = [f for f in file_list if not file_exists(hook, f)]
        if missing:
            print(f"Batch {batch_id}: missing files {missing}")
            return False
        return True

    def file_exists(hook, file_name):
        # files live under an upper-cased folder, e.g. CUSTOMERS/customers
        return hook.check_for_blob(CONTAINER, f"{file_name.upper()}/{file_name}")

    @task
    def table_load(table_name):
        pass

    batch_id = get_batchid()
    file_list = get_file_list()
    raw_file_check(batch_id, file_list)


process_raw_load()
