"""AWS contract tests only: Botocore Stubber intercepts calls; no cloud credentials/resources."""
import json,unittest
import boto3
from botocore.stub import Stubber
class Contract(unittest.TestCase):
    def client(self,service):
        return boto3.client(service,region_name="us-east-1",aws_access_key_id="FAKE_ONLY",aws_secret_access_key="FAKE_ONLY")
    def test_s3_object_layout(self):
        client=self.client("s3");body=b"record_id,revenue\n1,100\n"
        with Stubber(client) as stub:
            stub.add_response("put_object",{"ETag":'"synthetic"'},{"Bucket":"nexus-test-only","Key":"nexus/raw/source.csv","Body":body,"ContentType":"text/csv","ServerSideEncryption":"AES256"})
            r=client.put_object(Bucket="nexus-test-only",Key="nexus/raw/source.csv",Body=body,ContentType="text/csv",ServerSideEncryption="AES256")
            self.assertEqual(r["ETag"],'"synthetic"');stub.assert_no_pending_responses()
    def test_athena_query_contract(self):
        client=self.client("athena");sql="SELECT industry, SUM(revenue) AS revenue, SUM(profit) AS profit, COUNT(*) AS records FROM nexus_curated GROUP BY industry"
        args={"QueryString":sql,"QueryExecutionContext":{"Database":"nexus_lab"},"ResultConfiguration":{"OutputLocation":"s3://nexus-test-only/nexus/results/","EncryptionConfiguration":{"EncryptionOption":"SSE_S3"}},"WorkGroup":"nexus-sandbox","ClientRequestToken":"test-only-"+"0"*32}
        with Stubber(client) as stub:
            stub.add_response("start_query_execution",{"QueryExecutionId":"test-query-id"},args)
            self.assertEqual(client.start_query_execution(**args)["QueryExecutionId"],"test-query-id");stub.assert_no_pending_responses()
    def test_athena_result_contract(self):
        client=self.client("athena")
        with Stubber(client) as stub:
            stub.add_response("get_query_results",{"ResultSet":{"Rows":[{"Data":[{"VarCharValue":"industry"},{"VarCharValue":"revenue"}]},{"Data":[{"VarCharValue":"Banking"},{"VarCharValue":"2384000"}]}]}},{"QueryExecutionId":"test-query-id","MaxResults":100})
            r=client.get_query_results(QueryExecutionId="test-query-id",MaxResults=100)
            self.assertEqual(r["ResultSet"]["Rows"][1]["Data"][0]["VarCharValue"],"Banking");stub.assert_no_pending_responses()
if __name__=="__main__":unittest.main(verbosity=2)
