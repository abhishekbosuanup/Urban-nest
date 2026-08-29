USE urbannest;
INSERT INTO USER (name,email,password_hash,phone,nid_no,role) VALUES
('Ayesha Rahman','renter@urbannest.test','$2b$12$7P2tk5szd4JZ83yB3VMd3OMMWppQxTGrNfP8z4cLZqQIffZXgb8SK','01700000001','NID-1001','renter'),
('Farhan Ahmed','owner@urbannest.test','$2b$12$7P2tk5szd4JZ83yB3VMd3OMMWppQxTGrNfP8z4cLZqQIffZXgb8SK','01700000002','NID-1002','landlord'),
('UrbanNest Admin','admin@urbannest.test','$2b$12$7P2tk5szd4JZ83yB3VMd3OMMWppQxTGrNfP8z4cLZqQIffZXgb8SK','01700000003','NID-1003','admin');
INSERT INTO PROPERTY (landlord_id,title,description,address,city,price,bedrooms,washrooms,balconies,size_sqft,floor_no) VALUES
(2,'Sunlit Dhanmondi Apartment','A calm, well-kept family apartment close to everyday essentials.','Road 8, Dhanmondi','Dhaka',42000,3,2,2,1450,4),
(2,'Quiet Gulshan Studio','A compact, secure home for a single professional or student.','Gulshan Avenue','Dhaka',28000,1,1,1,620,6);
INSERT INTO AMENITY (property_id,name) VALUES (1,'Lift'),(1,'Parking'),(1,'Gas'),(1,'24/7 Security'),(2,'Lift'),(2,'Generator');
INSERT INTO ROOMMATE (property_id,renter_id,rent_per_seat,gender_preference,description) VALUES (1,1,14000,'female','One furnished room in a friendly, study-focused shared flat.');
INSERT INTO EMERGENCY_CONTACT (city,type,name,phone,address) VALUES
('Dhaka','police','National Emergency Service','999','Nationwide'),('Dhaka','ambulance','Dhaka Medical Ambulance','01713-370000','Dhaka Medical College Hospital'),('Dhaka','fire','Fire Service & Civil Defence','16163','Dhaka'),('All cities','hospital','National Emergency Service','999','Nationwide');
