import unittest
from rules import classify,extract,score
class Rules(unittest.TestCase):
 def test_limits(self):
  for values,expected in [((16,4999,1000,4.6),'Confirmado'),((15,4999,1000,4.6),'Descartado'),((16,5000,1000,4.6),'Descartado'),((16,4999,999,4.6),'Descartado'),((16,4999,1000,4.5),'Descartado'),((16,None,1000,4.6),'Pendente de verificação')]:
   self.assertEqual(classify(*values,15,5000,1000,4.6),expected)
 def test_extract(self):
  self.assertEqual(extract('Comissão de afiliados: 20%\n1,2 mil vendidos\nAvaliação do produto: 4,7'),(20,1200,4.7))
  self.assertEqual(extract('Desconto 20%\n500 visualizações'),(None,None,None))
 def test_score(self):self.assertIsNone(score(20,None,1000,4.6))
