let
    Source = Csv.Document(File.Contents("C:\NEXUS\curated.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers,{{"record_id",type text},{"industry",type text},{"region",type text},{"period",Int64.Type},{"revenue",Int64.Type},{"cost",Int64.Type},{"customers",Int64.Type},{"incidents",Int64.Type},{"date",type date},{"year",Int64.Type},{"month",Int64.Type},{"profit",Int64.Type},{"margin_pct",type number}},"en-US")
in
    Typed
