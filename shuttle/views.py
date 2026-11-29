from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import Shuttle
from .serializers import ShuttleSerializer


class ShuttleDetailView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        shuttle = Shuttle.objects.first()

        if not shuttle:
            return Response({
                "message": "No shuttle found."
            }, status=404)

        serializer = ShuttleSerializer(shuttle)

        return Response(serializer.data)

