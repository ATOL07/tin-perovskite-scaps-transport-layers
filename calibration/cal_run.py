# Runs every round marked "run": true in rounds.json (executed by cell 2 of run_calibration.ipynb)
import json
def run_rounds(path=os.path.join(CAL_DIR, 'rounds.json')):
    importlib.reload(bd); importlib.reload(cd)          # pick up edited device / builder files
    R = json.load(open(path, encoding='utf-8'))
    for r in R['rounds']:
        if not r.get('run', True):
            continue
        dev = cd.DEVICES[r['device']]
        grid = {(tuple(k.split('.')) if '.' in k else k): v for k, v in r['grid'].items()}
        os.makedirs(os.path.join(CAL_DIR, 'results'), exist_ok=True)
        csv_path = os.path.join(CAL_DIR, 'results', r['csv'])   # raw scan results live in results/
        n = int(np.prod([len(v) for v in grid.values()]))
        print(f"==== {r['name']}  ({n} points)\n     {r.get('why', '')}")
        scan(dev, grid, csv_path)
        summary(dev, csv_path, top=r.get('top', 8))

run_rounds()
