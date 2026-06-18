$py = "C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe"

& $py src/run_beir_contriever.py --datasets scidocs --batch-size 32 --score-batch-size 32
& $py src/run_beir_contriever.py --datasets trec-covid --batch-size 32 --score-batch-size 32
& $py src/run_beir_contriever.py --datasets quora --batch-size 32 --score-batch-size 32
