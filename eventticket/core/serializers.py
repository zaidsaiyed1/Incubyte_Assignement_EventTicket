from decimal import Decimal

from rest_framework import serializers

from .models import Booking, Category, Event


def parse_positive_whole_int(value, field_name='value'):
    """Validate that an input value is a whole integer >= 1 (no bool/float)."""
    if isinstance(value, bool) or isinstance(value, float):
        raise serializers.ValidationError(
            {field_name: f'{field_name} must be a whole number of at least 1.'}
        )
    if isinstance(value, int):
        parsed = value
    elif isinstance(value, str):
        stripped = value.strip()
        if not stripped.isdigit():
            raise serializers.ValidationError(
                {field_name: f'{field_name} must be a whole number of at least 1.'}
            )
        parsed = int(stripped)
    else:
        raise serializers.ValidationError(
            {field_name: f'{field_name} must be a whole number of at least 1.'}
        )

    if parsed < 1:
        raise serializers.ValidationError(
            {field_name: f'{field_name} must be at least 1.'}
        )
    return parsed


class CategorySerializer(serializers.ModelSerializer):
    """Serializer for event categories with soft-delete awareness."""

    id = serializers.IntegerField(source='category_id', read_only=True)
    name = serializers.CharField(source='category_name', max_length=100)

    class Meta:
        model = Category
        fields = ('id', 'name', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')

    def validate_name(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError('Category name cannot be blank.')
        qs = Category.objects.filter(category_name__iexact=cleaned, is_deleted=False)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                f'Category "{cleaned}" already exists.'
            )
        return cleaned


class EventSerializer(serializers.ModelSerializer):
    """Serializer translating between REST event payloads and Event model fields."""

    id = serializers.IntegerField(source='event_id', read_only=True)
    name = serializers.CharField(source='event_name', max_length=100)
    venue = serializers.CharField(source='event_venue', max_length=100)
    category = serializers.CharField(write_only=True)
    category_id = serializers.IntegerField(source='category_id_id', read_only=True)
    date_time = serializers.DateTimeField(source='event_startdate', required=False)
    event_startdate = serializers.DateTimeField(read_only=True)
    event_enddate = serializers.DateTimeField(required=False)
    ticket_price = serializers.DecimalField(
        source='event_ticket_price',
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.00'),
    )
    seats_available = serializers.IntegerField(
        source='event_seats_available',
        min_value=0,
    )

    class Meta:
        model = Event
        fields = (
            'id',
            'event_code',
            'name',
            'venue',
            'category',
            'category_id',
            'date_time',
            'event_startdate',
            'event_enddate',
            'ticket_price',
            'seats_available',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('id', 'category_id', 'created_at', 'updated_at')

    def to_internal_value(self, data):
        mutable = dict(data)
        alias_map = {
            'event_name': 'name',
            'event_venue': 'venue',
            'event_ticket_price': 'ticket_price',
            'event_seats_available': 'seats_available',
        }
        for src_key, target_key in alias_map.items():
            if target_key not in mutable and src_key in mutable:
                mutable[target_key] = mutable[src_key]

        if 'category' not in mutable and 'category_id' in mutable:
            mutable['category'] = mutable['category_id']

        raw_seats = mutable.get('seats_available')
        if isinstance(raw_seats, (bool, float)):
            raise serializers.ValidationError(
                {'seats_available': 'seats_available must be a whole integer.'}
            )

        if 'date_time' not in mutable and 'event_startdate' in mutable:
            mutable['date_time'] = mutable['event_startdate']

        validated = super().to_internal_value(mutable)
        return validated

    def validate_event_code(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError('event_code cannot be blank.')
        qs = Event.objects.filter(event_code=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                f'An event with code "{cleaned}" already exists.'
            )
        return cleaned

    def validate(self, attrs):
        startdate = attrs.get('event_startdate')
        if startdate is None and self.instance is None:
            raise serializers.ValidationError(
                {'date_time': 'date_time or event_startdate is required.'}
            )

        effective_start = startdate or (
            self.instance.event_startdate if self.instance else None
        )
        enddate = attrs.get('event_enddate')
        if enddate is None:
            if self.instance is None:
                attrs['event_enddate'] = effective_start
            effective_end = attrs.get('event_enddate') or self.instance.event_enddate
        else:
            effective_end = enddate

        if effective_start and effective_end and effective_end < effective_start:
            raise serializers.ValidationError(
                {'event_enddate': 'event_enddate cannot be earlier than start date.'}
            )
        return attrs

    def _resolve_category(self, raw_category):
        text = str(raw_category).strip()
        if not text:
            raise serializers.ValidationError({'category': 'Category is required.'})
        if text.isdigit():
            category = Category.objects.filter(
                pk=int(text), is_deleted=False
            ).first()
            if category is None:
                raise serializers.ValidationError(
                    {'category': f'Category with id {text} does not exist.'}
                )
            return category

        category = Category.objects.filter(
            category_name__iexact=text, is_deleted=False
        ).first()
        if category is None:
            category = Category.objects.create(category_name=text)
        return category

    def create(self, validated_data):
        raw_category = validated_data.pop('category')
        validated_data['category_id'] = self._resolve_category(raw_category)
        return Event.objects.create(**validated_data)

    def update(self, instance, validated_data):
        if 'category' in validated_data:
            raw_category = validated_data.pop('category')
            instance.category_id = self._resolve_category(raw_category)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['category'] = instance.category_id.category_name
        data['event_startdate'] = data['date_time']
        return data


class BookingSerializer(serializers.ModelSerializer):
    """Serializer for ticket bookings and cancellation responses."""

    id = serializers.IntegerField(source='booking_id', read_only=True)
    event_id = serializers.IntegerField(source='event_id_id', read_only=True)
    event_code = serializers.CharField(source='event_id.event_code', read_only=True)
    event_name = serializers.CharField(source='event_id.event_name', read_only=True)
    event_venue = serializers.CharField(source='event_id.event_venue', read_only=True)
    event_startdate = serializers.DateTimeField(
        source='event_id.event_startdate', read_only=True
    )
    tickets = serializers.IntegerField(source='booking_seats', read_only=True)
    user_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Booking
        fields = (
            'id',
            'event_id',
            'event_code',
            'event_name',
            'event_venue',
            'event_startdate',
            'tickets',
            'user_id',
            'total_price',
            'status',
            'created_at',
            'updated_at',
        )
        read_only_fields = fields
