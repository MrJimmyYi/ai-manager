import cv2
import supervision as sv
from ultralytics import YOLO

image = cv2.imread("/Users/yiji/Downloads/images.jpeg")
model = YOLO("yolov10m.pt")
result = model(image)[0]
detections = sv.Detections.from_ultralytics(result)

len(detections)

box_annotator = sv.BoxAnnotator()
label_annotator = sv.LabelAnnotator()

labels = [
    f"{class_name} {confidence:.2f}"
    for class_name, confidence
    in zip(detections['class_name'], detections.confidence)
]

# 标注识别框
annotated_image = box_annotator.annotate(scene=image, detections=detections)
# 标注识别标签和置信度
annotated_image = label_annotator.annotate(scene=annotated_image, detections=detections, labels=labels)
cv2.imwrite('demo01.png',annotated_image)