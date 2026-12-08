import unittest
from src.schemas import ExperimentConfig,ExperimentResult,PreprocessingConfig
from scripts.selection_quality_v2.policy import shortlist


def result(i,score,model='gaussian_nb',profile=None):
    cfg=ExperimentConfig(model,{'test_parameter':i},PreprocessingConfig(),experiment_id=str(i))
    return ExperimentResult(str(i),cfg,'success',mean_cv_macro_f1=score,cv_scores={'macro_f1':profile or [score]*3})

class SelectionQualityTests(unittest.TestCase):
    def test_plateau_does_not_crowd_out_competitors(self):
        h=[result(0,.5,'logistic_regression')]+[result(i,.7) for i in range(1,9)]+[result(9,.67,'svc'),result(10,.68,'svc'),result(11,.69,'logistic_regression')]
        picked=shortlist(h)
        self.assertEqual(len(picked),6)
        self.assertIn('0',[r.experiment_id for r in picked])
        self.assertIn('9',[r.experiment_id for r in picked])
        self.assertIn('10',[r.experiment_id for r in picked])
    def test_deterministic_no_test_or_budget_dependency(self):
        h=[result(0,.5,'logistic_regression')]+[result(i,.6+i/100) for i in range(1,10)]
        self.assertEqual([r.experiment_id for r in shortlist(h)],[r.experiment_id for r in shortlist(h)])
        self.assertEqual(shortlist(h)[0].experiment_id,'9')
    def test_failures_excluded_and_same_config_not_repeated(self):
        a=result(0,.5);bad=result(1,.99);bad.status='error'
        self.assertEqual(shortlist([a,a,bad]),[a])

if __name__=='__main__':unittest.main()
