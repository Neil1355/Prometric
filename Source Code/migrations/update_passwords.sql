-- Generated SQL Update Statements for Password Migration
-- Generated on 2026-04-05

-- Update Employee (Tutor) Passwords
UPDATE employee_personal SET password = '$2b$10$i1jSVzLG0mowdfkWT.EJB.QBa56SuqcFO.sW2UODGFD88p.bu9Kqa' WHERE email_id = 'akshatshah1@gmail.com';
UPDATE employee_personal SET password = '$2b$10$FEGSaI50vOPNPB7J/vBpeOLXXRZV.2rDYOzV2ZU8S86gce.E13vTC' WHERE email_id = 'neilbarot5@gmail.com';
UPDATE employee_personal SET password = '$2b$10$.ujPDU3HVGHJhZ/l9qrKo.H7kyn1gn5VIKM57ZdV9GqRjeeWGJAKu' WHERE email_id = 'devamin1@gmail.com';
UPDATE employee_personal SET password = '$2b$10$ALdQc6FKhGiartNSoQM7DucLU5MA7jFD4mhRIruyel8HIKwI8s41K' WHERE email_id = 'riapatel1@gmail.com';
UPDATE employee_personal SET password = '$2b$10$2S.9AdgoB2CO6HgR3xVw6uQOlQHyPH06aIrmKHY3AwSopgKo260pC' WHERE email_id = 'hetpatel1@gmail.com';
UPDATE employee_personal SET password = '$2b$10$AhuEiRRGo97glEpozchXye35yatAUnlDh3y/OWc5/rLVTaXuEmUIS' WHERE email_id = 'vedpatel1@gmail.com';

-- Update Student Passwords
UPDATE student SET password = '$2b$10$jvNQoA4.ojZU7/gaiSIMCetw37DdGiVWjBL9fdjVrB/jdAm7I5Hqm' WHERE student_id = 1;
UPDATE student SET password = '$2b$10$2M2Y3IYid..PYy2NdyFh6OwFVD0eG7pOQYXtCikgPrYuds617e.JC' WHERE student_id = 5;
UPDATE student SET password = '$2b$10$SeG8CUwNHvjSKphSbsHbPO06nZH1Cfi2WNPmWbXe24NKdGVWi0cdi' WHERE student_id = 3;
UPDATE student SET password = '$2b$10$lW.wtAh99MTjt9HOM0mvBeMrGd3UPExNEOSYXG25sLHGVeXFtoxQm' WHERE student_id = 2;
UPDATE student SET password = '$2b$10$3yFSD0i2NIQEKh0XemXP6eBrMGZc.RA67k.VRbk.xr6nw8qG1Az..' WHERE student_id = 4;

-- Update Manager Passwords
UPDATE managers SET password = '$2b$10$kIwbOx2OxPU7OYex1gWa5OT0LKyk/koEGtRXrxFZbZfnxFvnI4e3m' WHERE id = 1;

-- Verification
SELECT 'Employees' as role, Count(*) as total FROM employee_personal WHERE password LIKE '$2%' UNION ALL SELECT 'Students', Count(*) FROM student WHERE password LIKE '$2%' UNION ALL SELECT 'Managers', Count(*) FROM managers WHERE password LIKE '$2%';
