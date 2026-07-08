# Quick evaluation (no GUI blocking)

Use these from the project root with the virtual environment active.

```powershell
cd C:\Lito-CommaControls-Challenge
.\.venv\Scripts\Activate.ps1
$env:MPLBACKEND = "Agg"
```

## Single controller (100 segments)

```powershell
python tinyphysics.py --model_path ./models/tinyphysics.onnx --data_path ./data --num_segs 100 --controller pid
python tinyphysics.py --model_path ./models/tinyphysics.onnx --data_path ./data --num_segs 100 --controller lito
```

## Compare controllers + generate report

```powershell
python eval.py --model_path ./models/tinyphysics.onnx --data_path ./data --num_segs 100 --test_controller lito --baseline_controller pid
```

Open `report.html` in a browser for charts and aggregate scores.

## Full submission eval (5000 segments — slow)

```powershell
python eval.py --model_path ./models/tinyphysics.onnx --data_path ./data --num_segs 5000 --test_controller lito --baseline_controller pid
```

Submit `report.html` and your controller code to the comma.ai form when ready.
